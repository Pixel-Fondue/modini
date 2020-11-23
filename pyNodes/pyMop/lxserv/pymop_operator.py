# python
import traceback

import lx
import lxifc
import lxu
from modo.mathutils import Vector3, Matrix3, Matrix4

from pymop import utils
from pymop import preferences as prefs
from pymop.particles import ParticleSoup
from pymop.schematic import bless_schematics
from pymop.visitors import PyMopPointVisitor, PyMopPolyVisitor, PyMopMapVisitor, PyMopVisitor
# Load in Custom Classes
from pymop_extra import *


READ = lx.symbol.fECHAN_READ
WRITE = lx.symbol.fECHAN_WRITE
MESH_SRV = lx.service.Mesh()
SCENE_SRV = lxu.service.Scene()


class PyMopInstance(lxifc.PackageInstance):
    """ When creating any type of modifier, it is important to create an instance class to allow
        for multiple attachments of this modifier to objects in the scene. The way MODO works is
        that each modifier is a single item per scene. When you ar adding an modifier to an object
        you are just attaching a package. In order to attach the package multiple time we need to
        tell MODO the instance the package.
    """
    pass


class PyMopPackage(lxifc.Package, lxifc.ChannelUI):
    """ The package is what gets attached to a the mesh as the mesh operator. This is what the
        user interacts with and where we add the channels.
    """

    def pkg_SetupChannels(self, add_chan):
        """ Here we add channels using the lx.object.AddChannel object.

        Args:
            add_chan (lx.object.unknown): The COM object of the add channel.
        """
        # Cast the COM object into an lx AddChannel object.
        add_chan = lxu.object.AddChannel(add_chan)

        # Add toggle to enable/disable code execution
        add_chan.NewChannel(prefs.iATTR_EXEC, lx.symbol.sTYPE_BOOLEAN)
        add_chan.SetDefault(0, 0)

    def pkg_TestInterface(self, guid):
        """ This method is required so that nexus knows what instance of this package to support.
            Necessary to prevent query loops.

        Args:
            guid (128 bit noise): "GUIDs are structures containing 128 bits of pure noise,
            hopefully unique throughout all time and space."  - Foundry, SDK

        Returns:
            guid_test (boolean): True or False
        """
        return lx.service.GUID().Compare(guid, lx.symbol.u_PACKAGEINSTANCE) == 0

    def pkg_Attach(self):
        """ Attach calls out Instance class to create an instance of this package.

        Returns:
            this.Instance(): An instance of this package.
        """
        return PyMopInstance()


class PyMeshOperation(lxifc.MeshOperation):
    """ The MeshOperation is where the magic happens. We have worked hard to get here. """

    def __init__(self):

        self._pythonCode = ""
        self.eval_ok = True
        self.input_mesh_matrix = None
        self.channelDict = {}
        self.meshList = []
        self.curveList = []
        self.falloffList = []
        self.particleList = []

    def userVectorChannels(self, chan_name, chan_type='XYZ'):
        """ Method to return the values of a vector type object. Since a vector is really three
            channels that are wrapped in one, you can't just get the value outright.

        Args:
            chan_name (str): The name of the wrapper channel
            chan_type (str): The appendage values. ex. chanName.X where X is the appendage.

        Returns:
            (tuple): The value of each channel wrapped in a vector object.
        """
        if len(chan_type) == 3:
            return (self.channelDict[".".join((chan_name, chan_type[0]))],
                    self.channelDict[".".join((chan_name, chan_type[1]))],
                    self.channelDict[".".join((chan_name, chan_type[2]))])
        else:
            chanList = []
            for char in chan_type:
                chanList.append(self.channelDict[".".join((chan_name, char))])
            return chanList

    def mop_Evaluate(self, mesh, sel_type, sel_mode):
        """ Here is where we evaluate and edit the incoming mesh.

        Args:
            mesh (COM): The incoming mesh data
            sel_type (lxu.lxID4): selection tag lx.symbol.iSEL_POLYGON
                              lxu.utils.decodeID4(tag_type) = "VRTX"
            sel_mode (int): Mark mode for dealing with selections. lx.symbol.iMARK_ANY
        """
        meshObj = lx.object.Mesh(mesh)

        executable = self._pythonExecute

        # Get meshOp Item
        MOP_Item = lx.object.Item(self._item)

        # Get the core code. The pyMop editor will write out the code to the DESC tag of the node.
        execPython = utils.get_tag(MOP_Item, "DESC")

        # Rename accessors to make working in the editor clean.
        polyObj = lx.object.Polygon(meshObj.PolygonAccessor())
        pointObj = lx.object.Point(meshObj.PointAccessor())
        mapObj = lx.object.MeshMap(meshObj.MeshMapAccessor())

        # Initialize Visitors
        pointVisitorObj = PyMopPointVisitor
        polyVisitorObj = PyMopPolyVisitor
        mapVisitorObj = PyMopMapVisitor
        visitorObj = PyMopVisitor

        # Prep variables for editor
        scene = self._scene
        meshList = self.meshList
        curveList = self.curveList
        falloffList = self.falloffList
        particleList = self.particleList
        userChannels = self.channelDict
        userVectorChannels = self.userVectorChannels
        Time = self._Time

        # If there is any code available and evaluation is ok, lets do it!
        if len(execPython) > 0 and self.eval_ok and executable:
            try:
                # PyMop Secret Sauce. We just evaluate the code that was written in the editor.
                exec execPython

                # By default we just update the mesh. Users may need to update other aspects in
                # their own code.
                meshObj.SetMeshEdits(lx.symbol.f_MESHEDIT_GEOMETRY)

                # If execution was successful, clear the error line.
                utils.set_line(MOP_Item.Ident(), 0)

            except Exception as e:
                # If we run into an error we need to alert the user and show the error in the
                # pyMop Editor.
                lx.out(traceback.format_exc())
                try:
                    # Try to parse the error and set the error line.
                    ErrLine = False
                    tracebackLine = ""
                    tracebackInt = 0
                    tracebackText = traceback.format_exc()
                    tracebackMsg = []

                    for line in tracebackText.split("\n"):
                        if not ErrLine:
                            if "File \"<string>\", line" in line:
                                tracebackLine = line.split(", ")[1]
                                tracebackInt = int(tracebackLine.split(" ")[1])
                                ErrLine = True
                        else:
                            tracebackMsg.append(line)

                    lx.out("Error in " + tracebackLine + " on item: " + MOP_Item.UniqueName())
                    lx.out("\n".join(tracebackMsg))

                    # prep Error tag
                    #utils.set_tag(MOP_Item, tag="ERRO", value=tracebackInt)
                    # If editor is open highlight the line.
                    utils.set_line(MOP_Item.Ident(), tracebackInt)
                except:
                    lx.out(traceback.format_exc())

        elif executable:
            lx.out("PyMop:", MOP_Item.UniqueName(), "has error skipping execution!")

    def mop_SetTransform(self, matrix):
        """ Method that MODO uses to return the matrix of the input geometry.

        Args:
            matrix (matrix): The transformation matrix of the input geometry.
            ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        """
        self.input_mesh_matrix = matrix


class PyMopModifier(lxifc.Modifier):
    """ The Modifier is where we define and prep all channels that we will bea reading and writing
        from. The server will be calling this class and passing in the item and its evaluation item.
    """

    def __init__(self, item, item_eval):
        """ Here is where we prep the Attributes and Evaluation object with the channels and their
            indices.

        Args:
            item (lx.object.Unknown): The Item to the package is getting attached to
            item_eval (lx.object.Unknown): The Evaluation object that also contains the attributes
        """
        self._attr = lx.object.Attributes(item_eval)
        self._eval = lx.object.Evaluation(item_eval)
        self._add = self._eval.AddChannelName
        self._ptclSrv = lx.service.Particle()
        self._item = item
        self._time_index = self._eval.ReadTime()
        self._scene = lx.object.Item(item).Context()

        # Convert item to modo item
        MOP_Item = lx.object.Item(item)

        # Make sure the item has the required tags
        utils.check_tags(MOP_Item)

        # Mesh inputs
        self.mesh_cnt = 0
        self.mesh_idx_list = []
        meshIndexAppend = self.mesh_idx_list.append
        # Curve inputs
        self.curve_cnt = 0
        self.curve_idx_list = []
        curve_idx_app = self.curve_idx_list.append
        # particle inputs
        self.particle_cnt = 0
        self.ptcl_idx_list = []
        ptcl_idx_app = self.ptcl_idx_list.append
        self.ptcl_item_list = []
        ptcl_item_app = self.ptcl_item_list.append
        # Falloff inputs
        self.falloff_cnt = 0
        self.falloff_idx_list = []
        falloff_idx_app = self.falloff_idx_list.append

        # Mesh Output
        self._output_index = self._add(item, lx.symbol.sICHAN_MESHOP_OBJ, WRITE)

        # User Values
        self._execute_index = self._add(item, prefs.iATTR_EXEC, READ)

        # User Channels
        self.chan_cnt = 0
        self.u_chan_idx_list = []
        u_chan_idx_app = self.u_chan_idx_list.append

        # Schematic mesh inputs
        self.meshGraphs = lx.object.ItemGraph(self._scene.GraphLookup(prefs.SCHEM_MESH_GRAPH))
        for meshGraphID in range(self.meshGraphs.RevCount(item)):
            # get mesh graph
            meshGraph = self.meshGraphs.RevByIndex(item, meshGraphID)
            # add the meshGraphs index to a list
            meshIndexAppend(self._add(meshGraph, lx.symbol.sICHAN_MESH_MESH, READ))
            # Increment mesh count
            self.mesh_cnt += 1

        # Schematic curve inputs
        self.curveGraphs = lx.object.ItemGraph(self._scene.GraphLookup(prefs.SCHEM_CURV_GRAPH))
        for curveGraphID in range(self.curveGraphs.RevCount(item)):
            # get curve graph
            crvGraph = self.curveGraphs.RevByIndex(item, curveGraphID)
            # add the curveGraphs index to a list
            curve_idx_app(self._add(crvGraph, lx.symbol.sICHAN_MESH_CURVE_GROUP, READ))
            # increment curve count
            self.curve_cnt += 1

        # Schematic falloff inputs
        self.falloffGraphs = lx.object.ItemGraph(self._scene.GraphLookup(prefs.SCHEM_FALL_GRAPH))
        for falloffGraphID in range(self.falloffGraphs.RevCount(item)):
            # get curve graph
            fallGraph = self.falloffGraphs.RevByIndex(item, falloffGraphID)
            # add the curveGraphs index to a list
            falloff_idx_app(self._add(fallGraph, lx.symbol.sICHAN_FALLOFF_FALLOFF, READ))
            # increment curve count
            self.falloff_cnt += 1

        # Schematic particle inputs
        self.ptclGraphs = lx.object.ItemGraph(self._scene.GraphLookup(prefs.SCHEM_PTCL_GRAPH))
        for ptclGraphID in range(self.ptclGraphs.RevCount(item)):
            # get particle item
            self.ptclGraph = self.ptclGraphs.RevByIndex(item, ptclGraphID)
            ParticleItem = lx.object.ParticleItem(self.ptclGraph)
            if ParticleItem.test():
                # Prepare the particle to be read
                prepID = ParticleItem.Prepare(self._eval)
                ptcl_item_app(ParticleItem)
                ptcl_idx_app(int(prepID))
                # increment particle count
                self.particle_cnt += 1

        # User Channels
        bypass_list = ["meshOpObj", "enable", "selectionType", "pythonCode", "pythonExecute",
                       "useWorldXfrm"]
        # get the meshOp item and loop through all channels
        lx_object = lx.object.Item(item)
        for chan_id in range(lx_object.ChannelCount()):
            chan_symbol = lx_object.ChannelEvalType(chan_id)
            chan_name = lx_object.ChannelName(chan_id)
            chan_type = lx_object.ChannelType(chan_id)
            try:
                chan_storage = lx_object.ChannelStorageType(chan_id)
            except:
                chan_storage = None

            if chan_name not in bypass_list:
                chan_index = self._add(item, chan_name, READ)
                u_chan_idx_app([chan_index, chan_symbol, chan_name, chan_storage, chan_type])

            # Increment channel count
            self.chan_cnt += 1

    def mod_Test(self, item, index):
        """ This method is used to test weather or not any graphs have changed and thus the Mesh
            Operator should update. This update is not the mesh operator itself but an update to
            what is being piped into the mesh operator. If a new item is linked to the node we must
            update in order for the mesh operator to be aware of the connection.

        Args:
            item: The Item the package is applied to
            index: The index of the package

        Returns:
            (bool): True or False on weather or not the modifier should update its graphs
        """

        # Check to see if any channels have been added/removed
        lxObject = lx.object.Item(item)
        stayedTheSame = True

        if self.meshGraphs.RevCount(item) != self.mesh_cnt:
            stayedTheSame = False
        elif self.curveGraphs.RevCount(item) != self.curve_cnt:
            stayedTheSame = False
        elif self.ptclGraphs.RevCount(item) != self.particle_cnt:
            stayedTheSame = False
        elif self.falloffGraphs.RevCount(item) != self.falloff_cnt:
            stayedTheSame = False
        elif lxObject.ChannelCount() != self.chan_cnt:
            stayedTheSame = False

        return stayedTheSame

    def mod_Evaluate(self):
        """ Here is where we evaluate the modifier that will pass new and updated data into the
            mesh operator. We will need to create a value reference to write the data back into
            the mesh.
        """
        # initialize the meshOp and pass all channels
        meshOp = PyMeshOperation()

        # This is the mesh that will be edited (Geometry) input
        val_ref = lx.object.ValueReference(self._attr.Value(self._output_index, 1))
        val_ref.SetObject(meshOp)

        # Default Values
        meshOp._Time = self._attr.GetFlt(self._time_index)
        meshOp._item = self._item
        meshOp._scene = self._scene

        # User Values
        meshOp._pythonExecute = self._attr.GetFlt(self._execute_index)
        # List objects for Mesh inputs
        mesh_list_app = meshOp.meshList.append
        # List objects for Curve inputs
        curve_list_app = meshOp.curveList.append
        # List objects for Falloff inputs
        falloff_list_app = meshOp.falloffList.append
        # List objects for Particle inputs
        Particle_list_app = meshOp.particleList.append

        # Schematic mesh inputs
        for mesh_graph_idx in self.mesh_idx_list:
            # get mesh object
            mesh_filter = lx.object.MeshFilter(self._attr.Value(mesh_graph_idx, 0))
            # cast into mesh and add to list
            mesh_list_app(lx.object.Mesh(mesh_filter.Generate()))

        # Schematic curve inputs
        for curve_graph_idx in self.curve_idx_list:
            # Get curve object
            curve_graph = lx.object.ValueReference(self._attr.Value(curve_graph_idx, 0))
            # cast into CurveGroup and add to list
            curve_list_app(lx.object.CurveGroup(curve_graph.GetObject()))

        # Schematic falloff inputs
        for falloff_graph_idx in self.falloff_idx_list:
            # Get falloff object
            falloff_graph = lx.object.ValueReference(self._attr.Value(falloff_graph_idx, 0))
            # cast into CurveGroup and add to list
            falloff_list_app(lx.object.Falloff(falloff_graph.GetObject()))

        # Schematic particle inputs
        for i, ptcl_item in enumerate(self.ptcl_item_list):
            # Evaluate the particle item
            ptcl_eval = ptcl_item.Evaluate(self._attr, self.ptcl_idx_list[i])
            # cast evaluation into a tableau
            tabSrf = lx.object.TableauSurface(ptcl_eval)
            # initialize a particle soup
            pSoup = ParticleSoup()
            # use the soup to sample the tableau
            pSoup.Sample(tabSrf)
            # add the sampled particles to a list
            Particle_list_app(pSoup.particles)

        # User Channels
        floatList = ["float", "distance", "percent", "angle", "light", "time", "speed",
                     "force", "mass", "acceleration", "fpixel", "focallength", "color1"]
        intList = ["integer", "pixel", "boolean", "axis"]
        strList = ["string"]

        for channel in self.u_chan_idx_list:
            # List: [index, symbol, name, storage, type ]
            if channel[1] in floatList:
                meshOp.channelDict[channel[2]] = self._attr.GetFlt(channel[0])
            elif channel[1] in intList:
                meshOp.channelDict[channel[2]] = self._attr.GetInt(channel[0])
            elif channel[1] in strList:
                meshOp.channelDict[channel[2]] = self._attr.GetString(channel[0])
            elif channel[1] == "matrix4":
                meshOp.channelDict[channel[2]] = lx.object.Matrix(self._attr.Value(channel[0], 0))
            elif channel[1] == "quaternion":
                meshOp.channelDict[channel[2]] = lx.object.Quaternion(
                    self._attr.Value(channel[0], 0))


class PyMopServer(lxifc.EvalModifier):
    """ The EvalModifier is the server that is getting called by MODO to handle everything from
        creating the modifier instances to looping over the instances and evaluating them. This is
        the core of the MeshOp.
    """
    def __init__(self):
        # Get the scene service
        scn_svc = lx.service.Scene()
        # Get the item type of the meshOp
        self.itemType = scn_svc.ItemTypeLookup(prefs.SERVER_NAME)
        # setup initial values
        self.scene = None
        self.index = 0
        self.count = 0

    def eval_Reset(self, scene):
        """ Set the scene this modifier belongs to and reset the count for the Next() method.

        Args:
            scene (lx.object.Unknown): The scene item.
        """
        self.scene = lx.object.Scene(scene)
        self.index = 0
        self.count = self.scene.ItemCount(self.itemType)

    def eval_Next(self):
        """ The Next function is called repeatedly until we return 0, this allows
            us to loop over the mesh operator items in the scene. We increment the
            index variable and for each item, we return the item object that should
            have a modifier attached and the key channel for the modifier.

        Returns:
            (list): lx.object.Item and 0
        """
        # Check if last item
        if self.index >= self.count:
            return 0, 0
        else:
            # Get the item by its index
            item = self.scene.ItemByIndex(self.itemType, self.index)
            # increment the index for the next iteration
            self.index += 1
            return item, 0

    def eval_Alloc(self, item, index, item_eval):
        """ For each item, we allocate a nk_Modifier instance. create references to the channels it
            wants to read and write to, and cache the attributes interface needed to read their
            values during evaluation.

        Args:
            item (lx.object.Unknown): The item to attach the instance to
            index (int): The index of the instance
            item_eval (lx.object.Unknown): The evaluation object

        Returns:
            (lx.object.Modifier): An instance of the pyMopModifier() class
        """
        return PyMopModifier(item, item_eval)


# bless the schematic graphs.
graph_list = bless_schematics()

# When adding graphs to the node a modifier server needs the list to be joined by a space " "
tags = {lx.symbol.sMOD_TYPELIST: prefs.SERVER_NAME,
        lx.symbol.sMOD_GRAPHLIST: " ".join(graph_list)}
lx.bless(PyMopServer, prefs.SERVER_NAME, tags)

# When adding graphs to the node a package needs the list to be joined by a semicolon ";"
tags = {lx.symbol.sPKG_SUPERTYPE: lx.symbol.sITYPE_MESHOP,
        lx.symbol.sPKG_GRAPHS: ";".join(graph_list)}
lx.bless(PyMopPackage, prefs.SERVER_NAME, tags)

# Register the type in utils
utils.PYMOP_TYPE = SCENE_SRV.ItemTypeLookup(prefs.SERVER_NAME)
