# python
from typing import Tuple, Union
import sys
import math
import json
import traceback
from collections import namedtuple

import lx
import lxifc
import lxu
import modo
from modo.mathutils import Vector3, Matrix3, Matrix4

import pymop
from pymop import utils
from pymop.log import ModiniLog, LogTypes
from pymop.preferences import SERVER_NAME, LOG_NAME, Types, Channels, Schematic as SCHEM
from pymop.particles import ParticleSoup
from pymop.schematic import bless_schematics
from pymop.visitors import PyMopPointVisitor, PyMopPolyVisitor, PyMopMapVisitor, PyMopVisitor, PyMopEdgeVisitor
# Load in Custom Classes
from pymop_extra import *

READ = lx.symbol.fECHAN_READ
WRITE = lx.symbol.fECHAN_WRITE
MESH_SRV = lx.service.Mesh()
VALUE_SRV = lxu.service.Value()
SCENE_SRV = lxu.service.Scene()
LOG_SRV = lx.service.Log()
Unknown = lx.object.Unknown
user_channel = namedtuple("user_channel", "index symbol name storage type")


class PyMopInstance(lxifc.PackageInstance):
    """ When creating any type of modifier, it is important to create an instance class to allow
        for multiple attachments of this modifier to objects in the scene. The way MODO works is
        that each modifier is a single item per scene. When you ar adding a modifier to an object
        you are just attaching a package. In order to attach the package multiple time we need to
        tell MODO the instance the package.
    """
    pass


class PyMopPackage(lxifc.Package, lxifc.ChannelUI):
    """The package is what gets attached to the mesh as the mesh operator.

    Notes:
        This is what the user interacts with and where we add the channels.
    """

    def pkg_SetupChannels(self, add_chan: Unknown) -> None:
        """ Here we add channels using the lx.object.AddChannel object.

        Args:
            add_chan (unknown): The COM object of the add channel.
        """
        # Cast the COM object into an AddChannel object.
        utils.probe("pkg_SetupChannels", "start")
        add_chan = lxu.object.AddChannel(add_chan)
        # Add Code channel
        add_chan.NewChannel("code", lx.symbol.sTYPE_STRING)
        utils.probe("pkg_SetupChannels", "code channel added")

    def cui_UIHints(self, name: str, chan_hint: Unknown):
        """ Updates the channel hint object.

        Args:
            name (str): The name of the channel to set the hit for.
            chan_hint (Unknown): The channel Hint Object.
        """
        utils.probe("cui_UIHints", "name={} hint_type={}".format(name, type(chan_hint)))
        if name == "code":
            try:
                hints = lx.object.UIHints(chan_hint)
                # Set the height of the properties editor.
                # Looks like 10 is the max.
                hints.TextLines(10)
                utils.probe("cui_UIHints", "TextLines(10) set on code")
            except Exception:
                utils.probe("cui_UIHints", "FAILED:\n{}".format(traceback.format_exc()))
                raise

    def pkg_TestInterface(self, guid: str) -> bool:
        """ This method is required so that nexus knows what instance of this package to support.
            Necessary to prevent query loops.

        Args:
            guid (128 bit noise): "GUIDs are structures containing 128 bits of pure noise,
            hopefully unique throughout all time and space."  - Foundry, SDK

        Returns:
            guid_test (bool): True or False
        """
        return lx.service.GUID().Compare(guid, lx.symbol.u_PACKAGEINSTANCE) == 0

    def pkg_Attach(self) -> PyMopInstance:
        """ Attach calls out Instance class to create an instance of this package.

        Returns:
            (PyMopInstance): An instance of this package.
        """
        utils.probe("pkg_Attach", "creating PyMopInstance")
        return PyMopInstance()


class PyMeshOperation(lxifc.MeshOperation):
    """The MeshOperation is where the magic happens. We have worked hard to get here."""

    def __init__(self):
        """Initialization of the Python Mesh Operator Node."""
        self.logger = ModiniLog(LOG_NAME)
        self._pythonCode = ""
        self.input_mesh_matrix = None
        self.channel_dict = {}
        self.mesh_list = []
        self.curve_list = []
        self.falloff_list = []
        self.particle_list = []

    def user_vector_channels(self, chan_name: str, chan_type: str = "XYZ") -> Union[Tuple, Vector3]:
        """ Method to return the values of a vector type object. Since a vector is really three
            channels that are wrapped in one, you can't just get the value outright.

        Args:
            chan_name (str): The name of the wrapper channel
            chan_type (str): The appendage values. ex. chanName.X where X is the appendage.

        Returns:
            (tuple): The value of each channel wrapped in a vector object.
        """
        if len(chan_type) == 3:
            try:
                return Vector3(self.channel_dict.get(".".join((chan_name, chan_type[0])), 0),
                               self.channel_dict.get(".".join((chan_name, chan_type[1])), 0),
                               self.channel_dict.get(".".join((chan_name, chan_type[2]))), 0)
            except TypeError:
                return (self.channel_dict.get(".".join((chan_name, chan_type[0])), 0),
                        self.channel_dict.get(".".join((chan_name, chan_type[1])), 0),
                        self.channel_dict.get(".".join((chan_name, chan_type[2])), 0))
        else:
            chan_list = []
            for char in chan_type:
                chan_list.append(self.channel_dict.get(".".join((chan_name, char)), 0))
            return chan_list

    def mop_Evaluate(self, mesh: Unknown, sel_type: str, sel_mode: int) -> None:
        """ Here is where we evaluate and edit the incoming mesh.

        Args:
            mesh (COM): The incoming mesh data
            sel_type (lxu.lxID4): selection tag lx.symbol.iSEL_POLYGON
                              lxu.utils.decodeID4(tag_type) = "VRTX"
            sel_mode (int): Mark mode for dealing with selections. lx.symbol.iMARK_ANY
        """
        # If we have no code to execute, bail.
        if not self._pythonCode:
            return

        mesh_obj = lxu.object.Mesh(mesh)

        # Get meshOp Item
        mop_item = lxu.object.Item(self._item)
        # Recast user_vector_channels
        get_vector_chan = self.user_vector_channels

        # Rename accessors to make working in the editor clean.
        poly_obj = lxu.object.Polygon(mesh_obj.PolygonAccessor())
        point_obj = lxu.object.Point(mesh_obj.PointAccessor())
        edge_obj = lxu.object.Edge(mesh_obj.EdgeAccessor())
        map_obj = lxu.object.MeshMap(mesh_obj.MeshMapAccessor())

        # Initialize Visitors classes
        point_visitor_obj = PyMopPointVisitor
        poly_visitor_obj = PyMopPolyVisitor
        edge_visitor_obj = PyMopEdgeVisitor
        map_visitor_obj = PyMopMapVisitor
        visitor_obj = PyMopVisitor

        # Prep logging info for printing to the event log
        log = self.logger.log

        # Prep variables for editor
        scene = self._scene
        scene_time = self._Time
        mesh_list = self.mesh_list
        curve_list = self.curve_list
        falloff_list = self.falloff_list
        user_channels = self.channel_dict
        particle_list = self.particle_list
        # mop_matrix = self.input_mesh_matrix
        # Extract the matrix from the mesh item since mop_Set_Transform is not working on mac :(
        mop_matrix = utils.get_mesh_matrix(mesh_obj, scene_time, user_channels.get("useWorldXfrm"))

        try:
            # Update the locals/globals. This will better allow evaluation fo some nested methods.
            d = dict(locals(), **globals())
            # PyMop Secret Sauce. We just evaluate the code that was written in the editor.
            exec(self._pythonCode, d, d)

            # By default, we just update the mesh. Users may need to update other aspects in
            # their own code.
            mesh_obj.SetMeshEdits(lx.symbol.f_MESHEDIT_GEOMETRY)

            # If execution was successful, clear the error line.
            utils.set_line(mop_item.Ident(), 0)

        except Exception as e:
            # If we run into an error we need to alert the user and show the error in the.
            error = traceback.format_exc()
            # Try to parse the error and set the error line.
            error_line = utils.parse_error(error)
            # Print info to console.
            header = "Error on line {}: ({})".format(error_line, mop_item.UniqueName())
            except_log = log(header, LogTypes.MSG_ERROR)
            # Print the line that has the error.
            log(utils.get_code_block(error_line, self._rawCode), parent=except_log)
            # Print the exception.
            log("Exception:\n{}".format(e), parent=except_log)
            # If editor is open highlight the line.
            utils.set_line(mop_item.Ident(), error_line)

    def mop_SetTransform(self, matrix: lx.object.Matrix):
        """ Method that MODO uses to return the matrix of the input geometry.

        Args:
            matrix (matrix): The transformation matrix of the input geometry.
            ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        """
        # try:
        #     # Create a matrix value. On MacOS the result from a CreateValue must be stored as a
        #     # variable before casting as a type otherwise Modo will crash. :(
        #     matrix_value = VALUE_SRV.CreateValue(lx.symbol.sTYPE_MATRIX4)
        #     mop_matrix = lxu.object.Matrix(matrix_value)
        #     # Set the matrix value to the incoming matrix
        #     mop_matrix.Set4(matrix)
        #     self.input_mesh_matrix = mop_matrix
        # except Exception as e:
        #     # In case we get a failure, print it out and just pass the matrix as is.
        #     print(e)
        #     self.input_mesh_matrix = matrix

        # Currently not working on mac for modo 13 and 14 :(
        pass


class PyMopModifier(lxifc.Modifier):
    """ The Modifier is where we define and prep all channels that we will bea reading and writing
        from. The server will be calling this class and passing in the item and its evaluation item.
    """

    def __init__(self, item: Unknown, item_eval: Unknown):
        """ Here is where we prep the Attributes and Evaluation object with the channels and their
            indices.

        Args:
            item (Unknown): The Item to the package is getting attached to
            item_eval (Unknown): The Evaluation object that also contains the attributes
        """
        self._attr = lx.object.Attributes(item_eval)
        self._eval = lx.object.Evaluation(item_eval)
        self._add = self._eval.AddChannelName
        self._ptclSrv = lx.service.Particle()
        self._item = item
        self.idx_time = self._eval.ReadTime()
        self._scene = lx.object.Item(item).Context()

        utils.probe("PyMopModifier.__init__", "start item_type={}".format(type(item)))
        # Convert item to modo item
        mop_item = lx.object.Item(item)

        # Make sure the item has the required tags
        utils.probe("PyMopModifier.__init__", "before check_tags")
        utils.check_tags(lxu.object.Item(item))
        utils.probe("PyMopModifier.__init__", "after check_tags")

        # Mesh inputs
        self.mesh_cnt = 0
        self.mesh_idx_list = []
        mesh_idx_app = self.mesh_idx_list.append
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
        # Python Code Channel
        self.idx_code = self._add(item, "code", READ)
        # User Channels
        self.chan_cnt = 0
        self.u_chan_idx_list = []
        u_chan_idx_app = self.u_chan_idx_list.append

        # Schematic mesh inputs
        self.mesh_graphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM.MESH_GRAPH))
        for mesh_graph_id in range(self.mesh_graphs.RevCount(mop_item)):
            # get mesh graph
            mesh_graph = self.mesh_graphs.RevByIndex(mop_item, mesh_graph_id)
            # add the meshGraphs index to a list
            mesh_idx_app(self._add(mesh_graph, lx.symbol.sICHAN_MESH_MESH, READ))
            # Increment mesh count
            self.mesh_cnt += 1

        # Schematic curve inputs
        self.curve_graphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM.CURV_GRAPH))
        for curve_graph_id in range(self.curve_graphs.RevCount(mop_item)):
            # get curve graph
            crv_graph = self.curve_graphs.RevByIndex(mop_item, curve_graph_id)
            # add the curveGraphs index to a list
            curve_idx_app(self._add(crv_graph, lx.symbol.sICHAN_MESH_CURVE_GROUP, READ))
            # increment curve count
            self.curve_cnt += 1

        # Schematic falloff inputs
        self.falloff_graphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM.FALL_GRAPH))
        for falloff_graph_id in range(self.falloff_graphs.RevCount(mop_item)):
            # get curve graph
            fall_graph = self.falloff_graphs.RevByIndex(mop_item, falloff_graph_id)
            # add the curveGraphs index to a list
            falloff_idx_app(self._add(fall_graph, lx.symbol.sICHAN_FALLOFF_FALLOFF, READ))
            # increment curve count
            self.falloff_cnt += 1

        # Schematic particle inputs
        self.ptcl_graphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM.PTCL_GRAPH))
        for ptcl_graph_id in range(self.ptcl_graphs.RevCount(mop_item)):
            # get particle item
            self.ptcl_graph = self.ptcl_graphs.RevByIndex(mop_item, ptcl_graph_id)
            particle_item = lx.object.ParticleItem(self.ptcl_graph)
            if particle_item.test():
                # Prepare the particle to be read
                prep_id = particle_item.Prepare(self._eval)
                ptcl_item_app(particle_item)
                ptcl_idx_app(int(prep_id))
                # increment particle count
                self.particle_cnt += 1

        # User Channels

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

            if chan_name not in utils.BYPASS_CHAN or chan_name in ["useWorldXfrm"]:
                chan_index = self._add(item, chan_name, READ)
                chan_data = user_channel(index=chan_index, symbol=chan_symbol, name=chan_name,
                                         storage=chan_storage, type=chan_type)
                u_chan_idx_app(chan_data)

            # Increment channel count
            self.chan_cnt += 1

        utils.probe("PyMopModifier.__init__", "done mesh={} curve={} falloff={} particle={} chans={}".format(
            self.mesh_cnt, self.curve_cnt, self.falloff_cnt, self.particle_cnt, self.chan_cnt))

    def mod_Test(self, item: Unknown, index: int) -> bool:
        """ This method is used to test weather or not any graphs have changed and thus the Mesh
            Operator should update. This update is not the mesh operator itself but an update to
            what is being piped into the mesh operator. If a new item is linked to the node we must
            update in order for the mesh operator to be aware of the connection.

        Args:
            item (Unknown): The Item the package is applied to
            index (int): The index of the package

        Returns:
            (bool): True or False on weather or not the modifier should update its graphs
        """
        # Check to see if any channels have been added/removed
        lx_object = lx.object.Item(item)
        stayed_the_same = True

        if self.mesh_graphs.RevCount(item) != self.mesh_cnt:
            stayed_the_same = False
        elif self.curve_graphs.RevCount(item) != self.curve_cnt:
            stayed_the_same = False
        elif self.ptcl_graphs.RevCount(item) != self.particle_cnt:
            stayed_the_same = False
        elif self.falloff_graphs.RevCount(item) != self.falloff_cnt:
            stayed_the_same = False
        elif lx_object.ChannelCount() != self.chan_cnt:
            stayed_the_same = False

        return stayed_the_same

    def mod_Evaluate(self) -> None:
        """ Here is where we evaluate the modifier that will pass new and updated data into the
            mesh operator. We will need to create a value reference to write the data back into
            the mesh.
        """

        utils.probe("mod_Evaluate", "start")
        # initialize the meshOp and pass all channels
        mesh_op = PyMeshOperation()

        # This is the mesh that will be edited (Geometry) input
        val_ref = lx.object.ValueReference(self._attr.Value(self._output_index, 1))
        val_ref.SetObject(mesh_op)

        # Default Values
        mesh_op._Time = self._attr.GetFlt(self.idx_time)
        mesh_op._item = self._item
        mesh_op._scene = self._scene
        code = self._attr.GetString(self.idx_code)

        if code:
            # Store the code for line error
            mesh_op._rawCode = code.split("\n")
            # Compile the code to be run by this operator.
            mesh_op._pythonCode = compile(code, "pymop", "exec")

        # User Values
        # List objects for Mesh inputs
        mesh_list_app = mesh_op.mesh_list.append
        # List objects for Curve inputs
        curve_list_app = mesh_op.curve_list.append
        # List objects for Falloff inputs
        falloff_list_app = mesh_op.falloff_list.append
        # List objects for Particle inputs
        particle_list_app = mesh_op.particle_list.append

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
            tab_surf = lx.object.TableauSurface(ptcl_eval)
            # initialize a particle soup
            ptcl_soup = ParticleSoup(tab_surf)
            # use the soup to sample the tableau
            ptcl_soup.Sample()
            # add the sampled particles to a list
            particle_list_app(ptcl_soup.particles)

        # Get user channels (Input only)
        for channel in self.u_chan_idx_list:  # type: user_channel
            if channel.symbol in Types.double:
                mesh_op.channel_dict[channel.name] = self._attr.GetFlt(channel.index)
            elif channel.symbol in Types.integer:
                mesh_op.channel_dict[channel.name] = self._attr.GetInt(channel.index)
            elif channel.symbol in Types.string:
                mesh_op.channel_dict[channel.name] = self._attr.GetString(channel.index)
            elif channel.symbol == "matrix4":
                mesh_op.channel_dict[channel.name] = lx.object.Matrix(
                    self._attr.Value(channel.index, 0))
            elif channel.symbol == "quaternion":
                mesh_op.channel_dict[channel.name] = lx.object.Quaternion(
                    self._attr.Value(channel.index, 0))
            elif channel.symbol == "gradstack":
                mesh_op.channel_dict[channel.name] = lx.object.GradientFilter(
                    self._attr.Value(channel.index, 0))
                if channel.name[-1] in ["R", "X", "U"]:
                    mesh_op.channel_dict
            elif channel.symbol == "+intrange":
                int_range = lx.object.IntRange(self._attr.Value(channel.index, 0))
                mesh_op.channel_dict[channel.name] = utils.get_range(int_range)
            elif channel.symbol == "+pattern":
                mesh_op.channel_dict[channel.name] = lx.object.Pattern(
                    self._attr.Value(channel.index, 0))
            else:
                print(channel.name, "not supported!")


class PyMopServer(lxifc.EvalModifier):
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

    def eval_Reset(self, scene: Unknown) -> None:
        """ Set the scene this modifier belongs to and reset the count for the Next() method.

        Args:
            scene (Unknown): The scene item.
        """
        self.scene = lx.object.Scene(scene)
        self.index = 0
        self.count = self.scene.ItemCount(self.itemType)

    def eval_Next(self) -> Tuple[Union[lx.object.Item, int], int]:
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

    def eval_Alloc(self, item: Unknown, index: int, item_eval: Unknown) -> PyMopModifier:
        """ For each item, we allocate a nk_Modifier instance. create references to the channels it
            wants to read and write to, and cache the attributes interface needed to read their
            values during evaluation.

        Args:
            item (Unknown): The item to attach the instance to
            index (int): The index of the instance
            item_eval (Unknown): The evaluation object

        Returns:
            (PyMopModifier): An instance of the pyMopModifier() class
        """
        utils.probe("eval_Alloc", "index={} item_type={}".format(index, type(item)))
        return PyMopModifier(item, item_eval)


# bless the schematic graphs.
graph_list = bless_schematics()

# When adding graphs to the node a modifier server needs the list to be joined by a space " "
tags = {lx.symbol.sMOD_TYPELIST: SERVER_NAME,
        lx.symbol.sMOD_GRAPHLIST: " ".join(graph_list),
        lx.symbol.sSRV_LOGSUBSYSTEM: LOG_NAME}
lx.bless(PyMopServer, SERVER_NAME, tags)

# When adding graphs to the node a package needs the list to be joined by a semicolon ";"
tags = {lx.symbol.sPKG_SUPERTYPE: lx.symbol.sITYPE_MESHOP,
        lx.symbol.sPKG_GRAPHS: ";".join(graph_list)}
lx.bless(PyMopPackage, SERVER_NAME, tags)

# Register the type in utils
utils.PYMOP_TYPE = SCENE_SRV.ItemTypeLookup(SERVER_NAME)
