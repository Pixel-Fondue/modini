"""
The Python Mesh Operator has some additionally defined objects.
"""
# All imports that are usable within pyMop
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
from pymop.particles import ParticleSoup
from pymop.schematic import bless_schematics
from pymop.visitors import (PyMopPointVisitor, PyMopPolyVisitor, PyMopMapVisitor, PyMopVisitor,
                            PyMopEdgeVisitor)
# Load in Custom Classes
from pymop_extra import *


def point_obj():
    """Point allows you to select, manipulate and create verts"""
    return lx.object.Point(mesh_obj.PointAccessor())


def poly_obj():
    """Polygon allows you to select, create and remove polygons """
    return lx.object.Polygon(mesh_obj.PolygonAccessor())


def map_obj():
    """MeshMap allows you to manipulate and create all map types"""
    return lx.object.MeshMap(mesh_obj.MeshMapAccessor())


def mesh_obj():
    """The mesh_obj is the mesh item that comes through the Geometry link"""
    # Them mesh object passed into the operator to operate on.
    mesh = lx.object.Unknown
    return lx.object.Mesh(mesh)


def get_identity(lx_mesh):
    """ Method to return the item that an lx mesh is contained in.

    Args:
        lx_mesh: The lx.object.Mesh item

    Returns:
        (list): List that contains the items Ident and the items Unique Name
    """
    mesh = mesh_obj()
    # Ident   # Name
    [mesh002, Mesh] = utils.get_identity(lx_mesh=mesh)


def mesh_list():
    """meshList contains each mesh from Mesh Inputs in order from bottom to top"""
    # Channel object type
    chan_type = lx.symbol.sICHAN_MESH_MESH
    # Usage
    first_mesh = mesh_list[0]
    second_mesh = mesh_list[1]


def curve_list():
    """curveList contains each mesh from Curve Inputs in order from bottom to top"""
    # Channel object type
    chan_type = lx.symbol.sICHAN_MESH_CURVE_GROUP
    # Usage
    first_curve = curve_list[0]
    second_curve = curve_list[1]


def particle_list():
    """particleList contains a list of dictionaries for each particle item"""
    chan_type = SCHEM.PTCL_GRAPH
    # Usage
    first_particle_system = partivle_list[0]
    second_particle_system = partivle_list[1]


def user_channels():
    """user_channels is a dictionary of all user channels on the pyMop Item
    There are two names to a channel user_name and name. User name is allowed to have spaces
    while name is not. In this case you want to use the name of the channel. You can find this
    info in the Operator Info if you are not sure.
    """
    # The user_channels is just a dictionary so you just call get to ret the channel.
    value = user_channels.get("channel_name")


def storage_obj(s_type, s_size=1):
    """ Method to create a new storage object. just a light wrapped around the existing way to
        maye it shorter to write.

    Args:
        s_type (str): The type of data being stored.
        s_size (int): The size of the storage object.

    Returns:
        storageObj (lx.object.storage): The storage object
    """
    # Usage
    utils.storage_obj(s_type="f", s_size=1)
    # In this case 'f' stands for float and a size of 1 float
    utils.storage_obj(s_type="p", s_size=3)
    # in this case 'p' stands for point and a size of 3 points
    # THis is equivalent to lx.object.Storage()


def set_storage(data_obj, s_list, s_type=None):
    """ Method to set a storage object and dynamically update the size depending on the data
        passed in.

    Args:
        data_obj (lx.object.Storage()): The Storage object to set
        s_list (list(data)): The array of items to set in the storage object.
        s_type (str): The type of storage to set the object to

    Returns:
        None
    """
    # The storage object to set
    storage_obj = lx.object.storage()
    # The array of items to place in the storage object
    values = [(0, 1, 0), (1, 0, 0), (0, 0, 1)]
    # The type to make sure the storage object is
    Type = "p"
    utils.set_storage(data_obj=storage_obj, s_list=values, s_type=Type)


def invert_xform(matrix_list, as_list=True):
    """Method to invert the incoming matrix.

    Args:
        matrix_list (Martix3 list): The list format of a matrix3.
        as_list (bool): Return as list or Matrix3.

    Returns:
        mat3 (Matrix3 or list): The inverted matrix3
    """
    # Usage
    matrix = Matrix4()
    utils.invert_xform(matrix_list=matrix, as_list=True)


def make_transform(rot_matrix, position_vect):
    """ Method to combine a rotation matrix3 and a position vector3 into a matrix4 transform

    Args:
        rot_matrix: Matrix3 set
        position_vect: Vector3 set

    Returns:
        (modo.Matrix4): A Matrix4 transformation item.
    """
    rot_mat = Matrix3()
    pos_vect = Vector3()
    utils.make_transform(rot_matrix=rot_mat, position_vect=pos_vect)


def matrix_to_list(matrix, m_type="column"):
    """ Method to convert a matrix into a column or row matrix

    Args:
        matrix: The incoming matrix
        m_type: THe type of list to create, row or column

    Returns:
        (Matrix4 set): The list matrix
    """
    matrix = Matrix4()
    utils.matrix_to_list(matrix=matrix, m_type="column")


def list_to_mat(matrix_list, m_type="column"):
    """ Method to convert a matrix set into a modo Matrix class

    Args:
        matrix_list: The incoming matrix ser
        m_type: THe type of incoming list, row or column

    Returns:
        (Matrix4 or Matrix3): The modo matrix item
    """
    matrix = Matrix4()
    utils.list_to_mat(matrix_list=matrix, m_type="row")


def scene_time():
    """"This is the float value of the scenes time in seconds"""
    # Usage
    value = scene_time


def lerpf(float_from, float_to, value):
    """ Method for linear interpolation between two floats.

    Args:
        float_from (float): Float from
        float_to (float): Float to
        value (float): Blend value between from and to

    Returns:
        (float): The interpolated value
    """
    float_a = 1.0
    float_b = 10.0
    blend = 0.5
    utils.lerpf(float_from=float_a, float_to=float_b, value=blend)


def quat_slerp(quat_a, quat_b, value):
    """ Spherically interpolates between twp quaternions

    Notes:
        http://www.euclideanspace.com/maths/algebra/realNormedAlgebra/quaternions/slerp/index.htm

    Args:
        quat_a (modo.Quaternion): The Quaternion to interpolate from
        quat_b (modo.Quaternion): The Quaternion to interpolate to
        value (float): The bland value between quat_a and quat_b

    Returns:
        qm (modo.Quaternion): The spherical interpolation between qa and qb
    """
    # Usage
    quat_a = lx.object.Quaternion()
    quat_b = lx.object.Quaternion()
    blend = 0.5
    utils.quat_slerp(quat_a=quat_a, quat_b=quat_b, value=blend)


def sel_mode():
    """sel_mode is a variable that gets passed into the meshOp that contains selection info
    which you then use with a point visitor
    """
    # Usage:
    visitor_class = point_visitor_obj(point_obj)
    point_obj.Enumerate(sel_mode, visitor_class, 0)


def point_visitor_obj(point, init_extra=None, eval_extra=None):
    """point_visitor_obj is an lxifc.Visitor class with preloaded data.

    Args:
        point (lx.object.Point): The point object to iterate over.
        init_extra (str): The extra attributes to initialize.
        eval_extra (str): The extra attributes to evaluate.

    Contains:
        point_count (int): The count of points that were visited.
        point_idx (list[int]): List of index values from each point.
        point_id (list(int)): List of id's from each point.
    """
    # For a point Visitor you will need to pass the point_obj."
    # The point_obj is the PointAccessor that contains all of the"
    # points on a mesh"
    point_vis = point_visitor_obj(point_obj)
    # sel_mode is weather or not to only use selected points
    # otherwise use 0 to visit all points
    point_obj.Enumerate(sel_mode, point_vis, 0)
    # you can now get the values from the visitor
    pnt_idx = point_vis.point_idx
    # You can also add more to the visitor by replacing pass"
    # with your own code. For example: get the edge count of the point"
    _init = """self.pnt_edge_count = []"""
    _eval = """self.pnt_edge_count.append( self.point.EdgeCount())"""
    point_vis = point_visitor_obj(point_obj, _init, _eval)
    point_obj.Enumerate(0, point_vis, 0)
    pnt_edge_cnt = point_vis.pnt_edge_count


def poly_visitor_obj(poly, init_extra=None, eval_extra=None):
    """poly_visitor_obj is an lxifc.Visitor class with preloaded data.

    Args:
        poly (lx.object.Polygon): The point object to iterate over.
        init_extra (str): The extra attributes to initialize.
        eval_extra (str): The extra attributes to evaluate.

    Contains:
        poly_count (int): The count of polygons that were visited.
        poly_idx (list[int]): List of index values from each polygon.
        poly_id (list(int)): List of id's from each polygon.
    """
    # For a poly Visitor you will need to pass in the poly_obj."
    # The poly_obj is the PolygonAccessor that contains all of the"
    # polygons on a mesh"
    poly_vis = poly_visitor_obj(poly_obj, init ="pass", eval ="pass")

    # mode is whether or not to only use selected polys
    # otherwise use 0 to visit all polys
    poly_obj.Enumerate(sel_mode, poly_vis, 0)
    # you can now get the values from the visitor
    ply_idx = poly_vis.poly_idx

    # You can also add more to the visitor by replacing pass"
    # with your own code. For example: get the area of the polygon"
    _init = """self.p_area_list = []"""
    _eval = """self.p_area_list.append( self.poly.Area() )"""
    poly_vis = poly_visitor_obj(poly_obj, _init, _eval)
    poly_obj.Enumerate(0, poly_vis, 0)
    poly_area_list = poly_vis.p_area_list


def map_visitor_obj(map_item, init_extra=None, eval_extra=None):
    """poly_visitor_obj is an lxifc.Visitor class with preloaded data.

    Args:
        map_item (lx.object.MeshMap): The map object to iterate over.
        init_extra (str): The extra attributes to initialize.
        eval_extra (str): The extra attributes to evaluate.

    Contains:
        map_count (int): The count of maps that were visited.
        map_name (list[str]): List of names for each map.
        map_type (list[int]): List of map types.
        map_id (list(int)): List of id's from each map.
    """
    # For a map Visitor you will need to pass the map_obj."
    # The map_obj is the MeshMapAccessor that contains all of the"
    # maps on a mesh"
    map_vis = map_visitor_obj(map_obj)
    # sel_mode is whether or not to only use selected maps
    # otherwise use 0 to visit all maps
    map_obj.Enumerate(0, map_vis, 0)
    # you can now get the values from the visitor
    map_type_list = map_vis.mapType
    # You can also add more to the visitor by replacing pass
    # with your own code.


def visitor_obj(item, init_extra=None, eval_extra=None):
    """visitor_obj is an lxifc.Visitor class with only the shell of a visitor class.

    Args:
        item (lx.object.*): The element in which the iteration is occurring.
        init_extra (str): The extra attributes to initialize.
        eval_extra (str): The extra attributes to evaluate.
    """
    # Usage
    # The visitor first needs an item to visit. Lets give it a point object.
    my_point_obj = lx.object.Point(mesh_obj.PointAccessor())
    # We then need code to initiate inside the visitor
    _init = """self.point = Item\nself.point_id = []"""
    # We then need code to evaluate inside the visitor
    _eval = """pID = self.point.ID()\nself.point_id.append(pID)"""
    obj_visitor = visitor_obj(my_point_obj, _init, _eval)
    # Enumerate over item (0 = all, selected = mode)
    my_point_obj.Enumerate(0, obj_visitor, 0)
    # Get the values from the visitor
    pointIDList = obj_visitor.point_id


def remap(value, to_min, to_max, from_min, from_max, clamp=False, invert=False):
    """Method to remap a value based off of an input and output range.

    Args:
        value (float): The incoming value to remap
        to_min (float): Minimum range to map to
        to_max (float): Maximum range to map to
        from_min (float): Minimum range to map from
        from_max (float): Maximum range to map from
        clamp (bool): Whether or not to clamp the value between to_min and to_max
        invert (bool): Invert the output

    Returns:
        my_value (float): The remapped value
    """
    # Usage
    # If your value 1.234 is from a 0-1 range and want to remap it to 0-100 you would
    # set up the following
    value = 1.234
    remap_value = utils.remap(value, 0, 100, 0, 1)  # 123.4
    remap_value = utils.remap(value, 0, 100, 0, 1, invert = True)  # -23.4
    remap_value = utils.remap(value, 0, 100, 0, 1, clamp = True)  # 100
    remap_value = utils.remap(value, 0, 100, 0, 1, clamp = True, invert = True)  # 0


def get_vector_chan(chan_name, chan_type="XYZ"):
    """ Method to return the values of a vector type object. Since a vector is really three
        channels that are wrapped in one, you can't just get the value outright.

    Args:
        chan_name (str): The name of the wrapper channel
        chan_type (str): The appendage values. ex. chanName.X where X is the appendage.

    Returns:
        (tuple): The value of each channel wrapped in a vector object.
    """
    # usage
    vect_chan = get_vector_chan("channel_name", type="XYZ")
    user_channels = {"channel_name": "value"}
    # A user Vector channel names TestVectorChan of type XYZ will have 3 channels"
    # TestVectorChan.X, TestVectorChan.Y and TestVectorChan.Z"
    # type "ABC" will return:"
    # TestVectorChan.A, TestVectorChan.B and TestVectorChan.C"
    # Instead of this
    posX = user_channels.get("TestVectorChan.X")
    posY = user_channels.get("TestVectorChan.Y")
    posZ = user_channels.get("TestVectorChan.Z")
    # You can do this
    pos = get_vector_chan("TestVectorChan", "XYZ")
    # And then call pos.x, pos.y or pos.z


def Vector3(*a):
    """This is the TDSDK Vector3 class

    Args:
        a (float): Float values

    Returns:
        (Vector3): The initialized Vector3 object.
    """
    # Usage
    vector = Vector3(0, 1, 0)


def scene():
    """The Scene item that the meshOp belongs to"""
    # Object type
    scene = lxu.object.Scene()


def mop_item():
    """MOP_Item is the lxu Item of the meshOp itself"""
    mop_item = lxu.object.Item()
