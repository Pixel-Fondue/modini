# python
import os, math
import modo, lx, lxu, lxifc
import lxu.attributes
from modo import constants as c
from modo import Vector3
import traceback
import CustomClasses
from pyMop_helpers import (get_identity, make_transform, matrix_to_list, list_to_mat, check_tags,
                           remap, lerpf, quat_slerp, invert_xform, storage_object, set_storage)

# from CustomClasses import*

SERVER_NAME = "modini.pyMeshOp"
VALUE_NAME = "myStringValue"
sATTR_CODE = "pythonCode"
iATTR_EXEC = "pythonExecute"

SCHEM_MESH_GRAPH = "pyMOpMeshes"
SCHEM_MESH_NAME = "Mesh Inputs"
SCHEM_CURV_GRAPH = "pyMOpCurves"
SCHEM_CURV_NAME = "Curve Inputs"
SCHEM_PTCL_GRAPH = "pyMOpParticles"
SCHEM_PTCL_NAME = "Particle Inputs"
SCHEM_FALL_GRAPH = "pyMOpFalloffs"
SCHEM_FALL_NAME = "Falloff Inputs"

iIO_BYTE_READ = 1024
READ = lx.symbol.fECHAN_READ
WRITE = lx.symbol.fECHAN_WRITE

# Load in Custom Classes
try:
    CCFile = CustomClasses.__file__[:-1]
    with open(CCFile, "r") as CC:
        CCData = CC.read()
    # Execute code from Class in this file
    exec CCData
except Exception as e:
    print e.message, e.args


class pyMopPointVisitor(lxifc.Visitor):
    """ Visitor object that is set up for iterating over an lx.object.Point object. For each point
        in the item or selection, vis_Evaluate() gets called.
    """
    def __init__(self, point, init_extra=None, eval_extra=None):
        """ Prepare the visitor prior to iteration.

        Args:
            point (lx.object.Point): The point object to iterate over.
            init_extra (str): The extra attributes to initialize.
            eval_extra (str): The extra attributes to evaluate.
        """
        self.evalExtra = eval_extra
        self.point = point
        self.pCount = 0
        self.pointIndex = []
        self.pointID = []
        if init_extra:
            # If extra data is coming in, lets evaluate it as if it was written here.
            exec init_extra

    def vis_Evaluate(self):
        """ This method evaluates for every incoming visit. For this case for every point in the
            point object.
        """
        # Get the index of the current point
        pIndex = self.point.Index()
        # Get the index of the current point (Unique)
        pID = self.point.ID()
        self.pCount += 1
        self.pointIndex.append(pIndex)
        self.pointID.append(pID)
        if self.evalExtra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec self.evalExtra


class pyMopPolyVisitor(lxifc.Visitor):
    """ Visitor object that is set up for iterating over an lx.object.Polygon object. For each poly
        in the item or selection, vis_Evaluate() gets called.
    """
    def __init__(self, poly, init_extra=None, eval_extra=None):
        """ Prepare the visitor prior to iteration.

        Args:
            poly (lx.object.Polygon): The point object to iterate over.
            init_extra (str): The extra attributes to initialize.
            eval_extra (str): The extra attributes to evaluate.
        """
        self.evalExtra = eval_extra
        self.poly = poly
        self.pCount = 0
        self.polyIndex = []
        self.polyID = []
        if init_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec init_extra

    def vis_Evaluate(self):
        """ This method evaluates for every incoming visit. For this case for every polygon in the
            polygon object.
        """
        # Get the index of the current polygon
        pIndex = self.poly.Index()
        # Get the ID of the current polygon (Unique)
        pID = self.poly.ID()
        self.pCount += 1
        self.polyIndex.append(pIndex)
        self.polyID.append(pID)
        if self.evalExtra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec self.evalExtra


class pyMopMapVisitor(lxifc.Visitor):
    """ Visitor object that is set up for iterating over an lx.object.MeshMap object. For each map
        on the item, vis_Evaluate() gets called.
    """
    def __init__(self, map_item, init_extra=None, eval_extra=None):
        """ Prepare the visitor prior to iteration.

        Args:
            map_item (lx.object.MeshMap): The map object to iterate over.
            init_extra (str): The extra attributes to initialize.
            eval_extra (str): The extra attributes to evaluate.
        """
        self.evalExtra = eval_extra
        self.map = map_item
        self.mCount = 0
        self.mapName = []
        self.mapID = []
        self.mapType = []
        if init_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec init_extra

    def vis_Evaluate(self):
        """ This method evaluates for every incoming visit. For this case for every map in the
            map object.
        """
        # Get the type of the current map
        mType = self.map.Type()
        # Get the ID of the current map (unique)
        mID = self.map.ID()
        # Get the name of the current map
        mName = self.map.Name()
        self.mCount += 1
        self.mapName.append(mName)
        self.mapType.append(mType)
        self.mapID.append(mID)
        if self.evalExtra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec self.evalExtra


class pyMopVisitor(lxifc.Visitor):
    def __init__(self, item, init_extra=None, eval_extra=None):
        """ Generic visitor object that is set up for iterating over any lx.object that contains an
        iterator. For each item in the iterator, vis_Evaluate() gets called.

        Args:
            item lx.object.Item: The item in which the iteration is occurring.
            init_extra (str): The extra attributes to initialize.
            eval_extra (str): The extra attributes to evaluate.
        """
        self.item = item
        self.evalExtra = eval_extra
        if init_extra:
            exec init_extra

    def vis_Evaluate(self):
        """ This method evaluates for every incoming visit. For this case for every item in the
            objects iterator.
        """
        if self.evalExtra:
            exec self.eval_extra


class ParticleSoup(lxifc.TriangleSoup):
    """ A Triangle Soup object lets you sample attributes of verts and triangles on surfaces.
    """
    def __init__(self):
        """ We need to first initialize a Tableau service to get the TableauVertex object. This
            will allow us to read the attributes of each vertex from the tableau. To do this, we
            need to add the features we are interested in to the TableauVertex object.
        """
        # Initialize the Tableau service
        self.tab_srv = lx.service.Tableau()
        # Get the TableauVertex object
        self.vDesc = self.tab_srv.AllocVertex()
        # Add features we are interested in and store their id
        self.pID = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_ID)
        self.pPos = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_POS)
        self.pXfrm = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_XFRM)
        self.pItem = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_ITEM)
        self.pAge = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_AGE)
        # Initialize other variables
        self.particles = []
        self.has_id = False
        self.has_pos = False
        self.has_xfrm = False
        self.has_item = False
        self.has_age = False
        # Initialize our offset value. We will use this offset to read the data in the Tableau.
        self.offset = 0

    def Sample(self, tab_surface):
        """ Added method to handle calling the Sample method outside of this class. When we have a
            connected schematic item we will need to sample the surface os a tableau. Before we can
            sample the surface we must first check to see if any of the requested features are in
            the surface.

        Args:
            tab_surface (lx.object.TableauSurface):

        Returns:
            None
        """
        # Iterate over each added feature and check to see if the incoming surface contains any
        # of the requested features.
        for feature_idx in (self.pID, self.pPos, self.pXfrm, self.pItem, self.pAge):
            feature = tab_surface.FeatureByIndex(lx.symbol.iTBLX_PARTICLES, feature_idx)
            if feature == lx.symbol.sTBLX_PARTICLE_ID:
                self.has_id = True
            elif feature == lx.symbol.sTBLX_PARTICLE_POS:
                self.has_pos = True
            elif feature == lx.symbol.sTBLX_PARTICLE_XFRM:
                self.has_xfrm = True
            elif feature == lx.symbol.sTBLX_PARTICLE_ITEM:
                self.has_item = True
            elif feature == lx.symbol.sTBLX_PARTICLE_AGE:
                self.has_age = True

        # Sample the incoming surface using the TableauVertex object.
        tab_surface.SetVertex(self.vDesc)

        # Sample the surface: (Bounds to search in, scale, soup object)
        tab_surface.Sample(tab_surface.Bound(), 1.0, self)

        # It is possible custom plugins might not implement a Bounds, so we might need to pass in
        # a really big bounding box.
        # tab_surface.Sample(((-999.0, -999.0, -999.0), (999.0, 999.0, 999.0)), 1.0, self)

    def soup_Segment(self, seg_id, seg_type):
        """ This is called before each segment is iterated over. We use this to skip over segment
            types we are not interested in. For this case we are only interested in (Particles)
            and so we return true if the segment type is POINT. The Soup object will them pass the
            storage data for the segment to the soup_Vertex method.

        Args:
            seg_id (int): The id of the current segment.
            seg_type (symbol): Type of segment the current iteration is on.

        Returns:
            (bool): If this segment is a point
        """
        return seg_type == lx.symbol.iTBLX_SEG_POINT

    def soup_Vertex(self, storage):
        """ This gets called for every vertex in a segment. The incoming storage object is just a
            large array with all of the requested data bundled together. To extract the data we need
            to know how many individual values are in a feature and pull data. To do that we will
            use an offset value that we increment for every value.

        Args:
            storage [Array]: List of data in the tableau segment.

        Returns:
            (bool): Successfully read data.
        """

        storage.setType("f")
        storage.setSize(15)
        pDict = {}
        offset = 0
        if storage.size() > 0:
            if self.has_id:
                pDict["ID"] = storage[offset]
                offset += 1
            if self.has_pos:
                pDict["POS"] = (storage[offset], storage[offset + 1], storage[offset + 2])
                offset += 3
            if self.has_xfrm:
                pDict["XFRM"] = (storage[offset + 0], storage[offset + 3], storage[offset + 6],
                                 storage[offset + 1], storage[offset + 4], storage[offset + 7],
                                 storage[offset + 2], storage[offset + 5], storage[offset + 8])
                offset += 9
            if self.has_item:
                pDict["ITEM"] = storage[offset]
                offset += 1
            if self.has_age:
                pDict["AGE"] = storage[offset]
                offset += 1

            self.particles.append(pDict)
        return True

    def soup_Polygon(self, v0, v1, v2):
        """ This gets called for every triangle in a segment. Since we are only interesten in points
            for now. We just pass True

        Args:
            v0 (int): Index of vert 0.
            v1 (int): Index of vert 1.
            v2 (int): Index of vert 2.

        Returns:
            (bool): Success or Fail
        """
        return True


class Instance(lxifc.PackageInstance):
    """ When creating any type of modifier, it is important to create an instance class to allow
        for multiple attachments of this modifier to objects in the scene. The way MODO works is
        that each modifier is a single item per scene. When you ar adding an modifier to an object
        you are just attaching a package. In order to attach the package multiple time we need to
        tell MODO the instance the package.
    """
    pass


# Set up Schematics
class SchematicMeshInputs(lxifc.SchematicConnection):
    """ The SchematicConnection class is what we use to add item relationships to the schematic. By
        default, these inputs allow any item to be connected. This method allows us to check what
        we are trying to connect to the input and choose True or False for adding the link. If we
        return True, the link will show up as green. If we return False, the link will turn red.
    """
    def __init__(self):
        """ Handle any initialization here. For now, just initialize the scene service that will be
            used to determine item types.
        """
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):
        """ The flags that get attached to the item to determine how the connection looks.
            Connection types: lx.symbol.fSCON_*

        Args:
            item (lx.object.Unknown): The COM object of the item trying to connect to this input.

        Returns:
            (int): Connection type.
        """
        # Cast the COM object into an lx object
        item = lx.object.Item(item)

        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            # Tell MODO that we want to be able to attach multiple meshes to this input and
            # maintain the order.
            return lx.symbol.fSCON_ORDERED
        else:
            return 0

    def schm_AllowConnect(self, item_from, item_to):
        """ We have to option to determine whether or not to allow a connection. For this input we
            want to make sure that the item connection to the node is a mesh item

        Args:
            item_from (lx.object.Unknown): The COM object of the item trying to connect to this input.
            item_to (lx.object.Unknown): The COM object of the item this input is attached to.

        Returns:
            (boolean): True will allow connection False will show red
        """
        # Get the type a mesh is supposed to match.
        mesh_type = self.scn_svc.ItemTypeLookup(lx.symbol.sITYPE_MESH)
        # Cast the COM object into an lx object.
        item_from = lx.object.Item(item_from)

        # Test to see if this item_from is a mesh type.
        if item_from.TestType(mesh_type):
            # If it is, show the link as green and allow the connection.
            return True

        # If if is not, show the link as red and disallow the connection.
        return False

    def schm_GraphName(self):
        """ The name of the internal graph """
        return SCHEM_MESH_GRAPH


class SchematicCurveInputs(lxifc.SchematicConnection):
    """ The SchematicConnection class is what we use to add item relationships to the schematic. By
        default, these inputs allow any item to be connected. This method allows us to check what
        we are trying to connect to the input and choose True or False for adding the link. If we
        return True, the link will show up as green. If we return False, the link will turn red.
    """
    def __init__(self):
        """ Handle any initialization here. For now, just initialize the scene service that will be
            used to determine item types.
        """
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):
        """ The flags that get attached to the item to determine how the connection looks.
            Connection types: lx.symbol.fSCON_*

        Args:
            item (lx.object.Unknown): The COM object of the item trying to connect to this input.

        Returns:
            (int): Connection type.
        """
        # Cast the COM object into an lx object
        item = lx.object.Item(item)

        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            # Tell MODO that we want to be able to attach multiple meshes to this input and
            # maintain the order.
            return lx.symbol.fSCON_ORDERED
        else:
            return 0

    def schm_AllowConnect(self, item_from, item_to):
        """ We have to option to determine whether or not to allow a connection. For this input we
            want to make sure that the item connection to the node is a mesh item and contains at
            least one curve item.

        Args:
            item_from (lx.object.Unknown): The COM object of the item trying to connect to this input.
            item_to (lx.object.Unknown): The COM object of the item this input is attached to.

        Returns:
            (boolean): True will allow connection False will show red
        """
        # Get the type a mesh is supposed to match.
        mesh_type = self.scn_svc.ItemTypeLookup(lx.symbol.sITYPE_MESH)
        # Cast the COM object into an lx object
        item_from = lx.object.Item(item_from)

        # Test to see if this item_from is a mesh type.
        if item_from.TestType(mesh_type):
            # Get the curve iterator
            generator = modo.Mesh(item_from).geometry.polygons.iterCurves()
            # sum all items in generator
            if sum(1 for _ in generator) > 0:
                # If the generator has any values, a curve exists so we show the link as green
                # and allow the connection.
                return True
        # If no curves are found, show the link as red and disallow the connection.
        return False

    def schm_GraphName(self):
        """ The name of the internal graph """
        return SCHEM_CURV_GRAPH


class SchematicFalloffInputs(lxifc.SchematicConnection):
    """ The SchematicConnection class is what we use to add item relationships to the schematic. By
        default, these inputs allow any item to be connected. This method allows us to check what
        we are trying to connect to the input and choose True or False for adding the link. If we
        return True, the link will show up as green. If we return False, the link will turn red.
    """
    def __init__(self):
        """ Handle any initialization here. For now, just initialize the scene service that will be
            used to determine item types.
        """
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):
        """ The flags that get attached to the item to determine how the connection looks.
            Connection types: lx.symbol.fSCON_*

        Args:
            item (lx.object.Unknown): The COM object of the item trying to connect to this input.

        Returns:
            (int): Connection type.
        """
        item = lx.object.Item(item)

        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            return lx.symbol.fSCON_ORDERED
        else:
            return 0

    def schm_AllowConnect(self, item_from, item_to):
        """ We have to option to determine whether or not to allow a connection. For this input we
            want to make sure that the item connection to the node is a falloff item

        Args:
            item_from (lx.object.Unknown): The COM object of the item trying to connect to this input.
            item_to (lx.object.Unknown): The COM object of the item this input is attached to.

        Returns:
            (boolean): True will allow connection False will show red
        """
        falloff_type = self.scn_svc.ItemTypeLookup(lx.symbol.sITYPE_FALLOFF)
        item_from = lx.object.Item(item_from)

        # make sure item is of falloff type
        if item_from.TestType(falloff_type):
            return True

        return False

    def schm_GraphName(self):
        """ The name of the internal graph """
        return SCHEM_FALL_GRAPH


class SchematicParticleInputs(lxifc.SchematicConnection):
    """ The SchematicConnection class is what we use to add item relationships to the schematic. By
        default, these inputs allow any item to be connected. This method allows us to check what
        we are trying to connect to the input and choose True or False for adding the link. If we
        return True, the link will show up as green. If we return False, the link will turn red.
    """
    def __init__(self):
        """ Handle any initialization here. For now, just initialize the scene service that will be
            used to determine item types.
        """
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):
        """ The flags that get attached to the item to determine how the connection looks.
            Connection types: lx.symbol.fSCON_*

        Args:
            item (lx.object.Unknown): The COM object of the item trying to connect to this input.

        Returns:
            (int): Connection type.
        """
        item = lx.object.Item(item)
        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            return lx.symbol.fSCON_ORDERED
        return 0

    def schm_AllowConnect(self, item_from, item_to):
        """ We have to option to determine whether or not to allow a connection. For this input we
            want to make sure that the item connection to the node contains a particle item.

        Args:
            item_from (lx.object.Unknown): The COM object of the item trying to connect to this input.
            item_to (lx.object.Unknown): The COM object of the item this input is attached to.

        Returns:
            (boolean): True will allow connection False will show red
        """
        # create particle item
        particleItem = lx.object.ParticleItem()
        # test if item can be set
        if particleItem.set(item_from):
            return True
        return False

    def schm_GraphName(self):
        """ The name of the internal graph """
        return SCHEM_PTCL_GRAPH


class Package(lxifc.Package, lxifc.ChannelUI):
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
        add_chan.NewChannel(iATTR_EXEC, lx.symbol.sTYPE_BOOLEAN)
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
        return Instance()


class pyMeshOperation(lxifc.MeshOperation, lxu.attributes.DynamicAttributes):
    """ The MeshOperation is where the magic happens. We have worked hard to get here. """

    def __init__(self):
        lxu.attributes.DynamicAttributes.__init__(self)

        self._pythonCode = ""
        self.OkEval = True
        self.input_mesh_matrix = None

    def userVectorChannels(self, chanName, type='XYZ'):
        """ Method to return the values of a vector type object. Since a vector is really three
            channels that are wrapped in one, you can't just get the value outright.

        Args:
            chanName (str): The name of the wrapper channel
            type (str): The appendage values. ex. chanName.X where X is the appendage.

        Returns:
            (modo.Vector3): The value of each channel wrapped in a vector object.
        """
        if len(type) == 3:
            return Vector3(self.channelDict[chanName + "." + type[0]],
                           self.channelDict[chanName + "." + type[1]],
                           self.channelDict[chanName + "." + type[2]])
        else:
            chanList = []
            chanAppend = chanList.append
            for char in type:
                chanAppend(self.channelDict[chanName + "." + char])
            return chanList

    @staticmethod
    def set_line(item_name, line):
        """ Method to set up the set line command

        Args:
            item_name (str): The ident of the current node.
            line (str): The line number to set the error.
        """
        lx.command("PythonMeshOpEditor.SetLine", meshOpID=item_name, lineID=str(line))

    def mop_Evaluate(self, mesh, type, mode):
        """ Here is where we evaluate and edit the incoming mesh.

        Args:
            mesh (COM): The incoming mesh data
            type (lxu.lxID4): selection tag lx.symbol.iSEL_POLYGON
                              lxu.utils.decodeID4(tag_type) = "VRTX"
            mode (int): Mark mode for dealing with selections. lx.symbol.iMARK_ANY
        """
        meshObj = lx.object.Mesh(mesh)

        executable = self._pythonExecute

        # Get meshOp Item
        MOP_Ident = lx.object.Item(self._item).Ident()
        MOP_Item = modo.Item(MOP_Ident)
        # Get the core code
        execPython = MOP_Item.readTag("DESC")

        # Create Pre Definitions
        polyObj = lx.object.Polygon(meshObj.PolygonAccessor())
        pointObj = lx.object.Point(meshObj.PointAccessor())
        mapObj = lx.object.MeshMap(meshObj.MeshMapAccessor())

        # Initialize Visitors
        pointVisitorObj = pyMopPointVisitor
        polyVisitorObj = pyMopPolyVisitor
        mapVisitorObj = pyMopMapVisitor
        visitorObj = pyMopVisitor

        # Prep variables for editor
        scene = self._scene
        meshList = self.meshList
        curveList = self.curveList
        falloffList = self.falloffList
        particleList = self.particleList
        userChannels = self.channelDict
        userVectorChannels = self.userVectorChannels
        Time = self._Time

        if len(execPython) > 0:
            # if executable is enabled place code here and execute
            if executable and self.OkEval:
                try:
                    # PyMop Secret Sauce. We just evaluate the code that was written in the
                    # pyMop Editor.
                    exec execPython

                    # Be default we just update the mesh. Users may need to update other aspects in
                    # their own code.
                    meshObj.SetMeshEdits(lx.symbol.f_MESHEDIT_GEOMETRY)

                    # If execution was successful, clear the error line.
                    self.set_line(MOP_Item.name, 0)

                except Exception as e:
                    # If we rin into an error we need to alert the user and show the error in the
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

                        lx.out("Error in " + tracebackLine + " on item: " + MOP_Item.name)
                        lx.out("\n".join(tracebackMsg))

                        # prep Error tag
                        self.set_line(MOP_Item.name, tracebackInt)
                    except:
                        lx.out(traceback.format_exc())

            elif not self.OkEval:
                lx.out("Something is horribly wrong...")

    def mop_SetTransform(self, matrix):
        """ Method that MODO uses to return the matrix of the input geometry.

        Args:
            matrix (matrix): The transformation matrix of the input geometry.
            ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        """
        self.input_mesh_matrix = matrix


class pyMopModifier(lxifc.Modifier):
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
        MOP_Ident = lx.object.Item(self._item).Ident()
        MOP_Item = modo.Item(MOP_Ident)
        # Make sure the item has the required tags
        check_tags(MOP_Item)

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
        self._execute_index = self._add(item, iATTR_EXEC, READ)

        # User Channels
        self.chan_cnt = 0
        self.u_chan_idx_list = []
        u_chan_idx_app = self.u_chan_idx_list.append

        # Schematic mesh inputs
        self.meshGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_MESH_GRAPH))
        for meshGraphID in xrange(self.meshGraphs.RevCount(item)):
            # get mesh graph
            meshGraph = self.meshGraphs.RevByIndex(item, meshGraphID)
            # add the meshGraphs index to a list
            meshIndexAppend(self._add(meshGraph, lx.symbol.sICHAN_MESH_MESH, READ))
            # Increment mesh count
            self.mesh_cnt += 1

        # Schematic curve inputs
        self.curveGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_CURV_GRAPH))
        for curveGraphID in xrange(self.curveGraphs.RevCount(item)):
            # get curve graph
            crvGraph = self.curveGraphs.RevByIndex(item, curveGraphID)
            # add the curveGraphs index to a list
            curve_idx_app(self._add(crvGraph, lx.symbol.sICHAN_MESH_CURVE_GROUP, READ))
            # increment curve count
            self.curve_cnt += 1

        # Schematic falloff inputs
        self.falloffGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_FALL_GRAPH))
        for falloffGraphID in xrange(self.falloffGraphs.RevCount(item)):
            # get curve graph
            fallGraph = self.falloffGraphs.RevByIndex(item, falloffGraphID)
            # add the curveGraphs index to a list
            falloff_idx_app(self._add(fallGraph, lx.symbol.sICHAN_FALLOFF_FALLOFF, READ))
            # increment curve count
            self.falloff_cnt += 1

        # Schematic particle inputs
        self.ptclGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_PTCL_GRAPH))
        for ptclGraphID in xrange(self.ptclGraphs.RevCount(item)):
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
        bypassList = ["meshOpObj", "enable", "selectionType", "pythonCode", "pythonExecute",
                      "useWorldXfrm"]
        # get the meshOp item and loop through all userChannels
        lx_object = lx.object.Item(item)
        for chanID in xrange(lx_object.ChannelCount()):
            chanSymbol = lx_object.ChannelEvalType(chanID)
            chanName = lx_object.ChannelName(chanID)
            chanType = lx_object.ChannelType(chanID)
            try:
                chanStorage = lx_object.ChannelStorageType(chanID)
            except:
                chanStorage = None

            if chanName not in bypassList:
                chan_index = self._add(item, chanName, READ)
                # [index, symbol, name ]
                u_chan_idx_app([chan_index, chanSymbol, chanName, chanStorage, chanType])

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
        meshOp = pyMeshOperation()

        # This is the mesh that will be edited (Geometry) input
        val_ref = lx.object.ValueReference(self._attr.Value(self._output_index, 1))
        val_ref.SetObject(meshOp)

        # Default Values
        meshOp._Time = self._attr.GetFlt(self._time_index)
        meshOp._item = self._item
        meshOp._scene = self._scene

        # User Values
        meshOp._pythonExecute = self._attr.GetFlt(self._execute_index)
        meshOp.channelDict = {}
        # List objects for Mesh inputs
        meshOp.meshList = []
        mesh_list_app = meshOp.meshList.append
        # List objects for Curve inputs
        meshOp.curveList = []
        curve_list_app = meshOp.curveList.append
        # List objects for Falloff inputs
        meshOp.falloffList = []
        falloff_list_app = meshOp.falloffList.append
        # List objects for Particle inputs
        meshOp.particleList = []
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


class pyMopServer(lxifc.EvalModifier):
    """ The EvalModifier is the server that is getting called by MODO to handle everything from
        creating the modifier instances to looping over the instances and evaluating them. This is
        the core of the MeshOp.
    """
    def __init__(self):
        # Get the scene service
        scn_svc = lx.service.Scene()
        # Get the item type of the meshOp
        self.itemType = scn_svc.ItemTypeLookup(SERVER_NAME)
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
        return pyMopModifier(item, item_eval)


# Give your schematic blessings. This will initialize the graphs in mod and allow them to be added
# to the custom node via the lx.symbol.sMOD_GRAPHLIST tag.

tags = {lx.symbol.sSRV_USERNAME: SCHEM_MESH_NAME}
lx.bless(SchematicMeshInputs, SCHEM_MESH_GRAPH, tags)

tags = {lx.symbol.sSRV_USERNAME: SCHEM_CURV_NAME}
lx.bless(SchematicCurveInputs, SCHEM_CURV_GRAPH, tags)

tags = {lx.symbol.sSRV_USERNAME: SCHEM_FALL_NAME}
lx.bless(SchematicFalloffInputs, SCHEM_FALL_GRAPH, tags)

tags = {lx.symbol.sSRV_USERNAME: SCHEM_PTCL_NAME}
lx.bless(SchematicParticleInputs, SCHEM_PTCL_GRAPH, tags)

# __ bless the meshOp __

# Add all schematic graphs to a list
graphList = (SCHEM_MESH_GRAPH, SCHEM_CURV_GRAPH, SCHEM_FALL_GRAPH, SCHEM_PTCL_GRAPH)

# When adding graphs to the node a modifier server needs the list to be joined by a space " "
tags = {lx.symbol.sMOD_TYPELIST: SERVER_NAME,
        lx.symbol.sMOD_GRAPHLIST: " ".join(graphList)}
lx.bless(pyMopServer, SERVER_NAME, tags)

# When adding graphs to the node a package needs the list to be joined by a semicolon ";"
tags = {lx.symbol.sPKG_SUPERTYPE: lx.symbol.sITYPE_MESHOP,
        lx.symbol.sPKG_GRAPHS: ";".join(graphList)}
lx.bless(Package, SERVER_NAME, tags)
