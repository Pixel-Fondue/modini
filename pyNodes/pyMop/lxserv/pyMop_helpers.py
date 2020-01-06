# python
"""
A group of helpers used to assist in various parts of pyMop
"""
import os
from lx.service import Mesh as MeshService
from lx.object import StringTag
from lxu import lxID4
from modo import Matrix3, Matrix4

# Global services
MESH_SERVICE = MeshService()


# File Management
def dir_walk(path, count, sub=None):
    """ Method to help with walking out of a given directory.

    Args:
        path (str): The path to start walking up
        count (int): The times to walk up
        sub (str): After walking join this string to the path
    Returns:
        path (str): The directory leveled up by count
    """
    # If the path is a file go up one extra level
    if os.path.isfile(path):
        count += 1

    for i in range(count):
        # Get the directory the current file/dir is at
        path = os.path.dirname(path)

    # If we are adding a directory after the walk
    if sub is not None:
        # If the incoming sub is a list, add all.
        if type(sub) is list:
            for sub_item in sub:
                path = os.path.join(path, sub_item)
        else:
            # Otherwise add the directory/file to the
            path = os.path.join(path, sub)

    return path


# Math Helpers
def make_transform(rot_matrix, position_vect):
    """ Method to combine a rotation matrix3 and a position vector3 into a matrix4 transform

    Args:
        rot_matrix: Matrix3 set
        position_vect: Vector3 set

    Returns:
        (modo.Matrix4): A Matrix4 transformation item.
    """
    # Load the matrix3 into the matrix4 list and add position
    mat4 = [[rot_matrix[0][0], rot_matrix[0][1], rot_matrix[0][2], 0],
            [rot_matrix[1][0], rot_matrix[1][1], rot_matrix[1][2], 0],
            [rot_matrix[2][0], rot_matrix[2][1], rot_matrix[2][2], 0],
            [position_vect[0], position_vect[1], position_vect[2], 0]]
    # Cast list into matrix4
    return Matrix4(mat4)


def matrix_to_list(matrix, m_type="column"):
    """ Method to convert a matrix into a column or row matrix

    Args:
        matrix: The incoming matrix
        m_type: THe type of list to create, row or column

    Returns:
        (Matrix4 set): The list matrix
    """
    MatSize = len(matrix)
    MatList = None

    if m_type == "column":
        if MatSize == 3:
            MatList = [matrix[0][0], matrix[1][0], matrix[2][0],
                       matrix[0][1], matrix[1][1], matrix[2][1],
                       matrix[0][2], matrix[1][2], matrix[2][2]]
        elif MatSize == 4:
            MatList = [matrix[0][0], matrix[1][0], matrix[2][0], matrix[3][0],
                       matrix[0][1], matrix[1][1], matrix[2][1], matrix[3][1],
                       matrix[0][2], matrix[1][2], matrix[2][2], matrix[3][2],
                       matrix[0][3], matrix[1][3], matrix[2][3], matrix[3][3]]

    elif m_type == "row":
        if MatSize == 3:
            MatList = [matrix[0][0], matrix[0][1], matrix[0][2],
                       matrix[1][0], matrix[1][1], matrix[1][2],
                       matrix[2][0], matrix[2][1], matrix[2][2]]
        elif MatSize == 4:
            MatList = [matrix[0][0], matrix[0][1], matrix[0][2], matrix[0][3],
                       matrix[1][0], matrix[1][1], matrix[1][2], matrix[1][3],
                       matrix[2][0], matrix[2][1], matrix[2][2], matrix[2][3],
                       matrix[3][0], matrix[3][1], matrix[3][2], matrix[3][3]]
    return MatList


def list_to_mat(matrix_list, m_type="column"):
    """ Method to convert a matrix set into a modo Matrix class

    Args:
        matrix_list: The incoming matrix ser
        m_type: THe type of incoming list, row or column

    Returns:
        (Matrix4 or Matrix3): The modo matrix item
    """
    MatSize = len(matrix_list)
    Matrix = None
    if m_type == "column":
        if MatSize == 9:
            Matrix = Matrix3([[matrix_list[0], matrix_list[3], matrix_list[6]],
                              [matrix_list[1], matrix_list[4], matrix_list[7]],
                              [matrix_list[2], matrix_list[5], matrix_list[8]]])
        elif MatSize == 16:
            Matrix = Matrix4([[matrix_list[0], matrix_list[4], matrix_list[8], matrix_list[12]],
                              [matrix_list[1], matrix_list[5], matrix_list[9], matrix_list[13]],
                              [matrix_list[2], matrix_list[6], matrix_list[10], matrix_list[14]],
                              [matrix_list[3], matrix_list[7], matrix_list[11], matrix_list[15]]])
    if m_type == "row":
        if MatSize == 9:
            Matrix = Matrix3([[matrix_list[0], matrix_list[1], matrix_list[2]],
                              [matrix_list[3], matrix_list[4], matrix_list[5]],
                              [matrix_list[6], matrix_list[7], matrix_list[8]]])
        elif MatSize == 16:
            Matrix = Matrix4([[matrix_list[0], matrix_list[1], matrix_list[2], matrix_list[3]],
                              [matrix_list[4], matrix_list[5], matrix_list[6], matrix_list[7]],
                              [matrix_list[8], matrix_list[9], matrix_list[10], matrix_list[11]],
                              [matrix_list[12], matrix_list[13], matrix_list[14], matrix_list[15]]])
    return Matrix


# Item Helpers
def get_identity(lx_mesh):
    """ Method to return the item that an lx mesh is contained in.

    Args:
        lx_mesh: The lx.object.Mesh item

    Returns:
        (list): List that contains the items Ident and the items Unique Name
    """

    item = MESH_SERVICE.ItemFromMesh(lx_mesh)

    return [item.Ident(), item.UniqueName()]


def check_tags(modo_item):
    if not modo_item.hasTag("DESC"):
        tagID = lxID4("DESC")
        tag = StringTag(modo_item)
        tag.Set(tagID, "")
    if not modo_item.hasTag("ERRO"):
        tagErrorID = lxID4("ERRO")
        tagError = StringTag(modo_item)
        tagError.Set(tagErrorID, str(0))