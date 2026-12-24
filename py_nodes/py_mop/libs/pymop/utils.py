# python
"""
A group of helpers used to assist in various parts of pyMop
"""
from copy import deepcopy
from collections import OrderedDict
import re
import os
import sys
import math
import json
from typing import List, Any

import lx
import lxu
from modo.dialogs import yesNo, alert
from modo import Matrix3, Matrix4, Quaternion

# Global services
MESH_SRV = lx.service.Mesh()
PLAT_SRV = lx.service.Platform()
CMD_SRV = lx.service.Command()
SCENE_SRV = lxu.service.Scene()
VALUE_SRV = lxu.service.Value()
SCENE_SEL = lxu.select.SceneSelection()
ITEM_SEL = lxu.select.ItemSelection()
CHAN_SEL = lxu.select.ChannelSelection()

# Global values
QT_APP = None
MODO_MAIN = None
EDITORS = {}
ERRORS = {}
ACTIVE_PYMOP_CODE = ""
EXPANDED = False
PYMOP_TYPE = None
HELP_TEXT = None
LIST_TYPE = []
DICT_TYPE = {}
MESH_TYPE = SCENE_SRV.ItemTypeLookup("mesh")
BYPASS_CHAN = ["meshOpObj", "enable", "selectionType", "useWorldXfrm", "code"]
TYPE_LOOKUP = {"gradstack": "gradient", "+intrange": "intrange", "+pattern": "pattern",
               "none": "divider", "matrix4": "matrix"}
CHAN_LOOKUP = {lx.symbol.iCHANMODE_RGB: "vecRGB", lx.symbol.iCHANMODE_RGBA: "vecRGBA",
               lx.symbol.iCHANMODE_UV: "vecUV", lx.symbol.iCHANMODE_UVW: "vecUVW",
               lx.symbol.iCHANMODE_XY: "vecXY", lx.symbol.iCHANMODE_XYZ: "vecXYZ",
               lx.symbol.iCHANMODE_SCALAR: "scalar"}
IDENTITY = ((1.0, 0.0, 0.0, 0.0),
            (0.0, 1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0, 0.0),
            (0.0, 0.0, 0.0, 1.0))


# Debug probes
def probe(where, msg=""):
    """ Print a debug probe line to the Modo event log and the Python console.

    Args:
        where (str): The place in the code that the probe came from.
        msg (str): Extra info to print with the probe.
    """
    try:
        line = "[PYMOP PROBE] {}: {}".format(where, msg)
        try:
            lx.out(line)
        except Exception:
            print(line)
    except Exception:
        pass


# File Management
def dir_walk(path, count, sub=None):
    """ Method to help with walking out of a given directory.

    Args:
        path (str): The path to start walking up
        count (int): The times to walk up
        sub (list((str)): After walking join this string to the path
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
    if sub:
        if isinstance(sub, (tuple, list)):
            for sub_dir in sub:
                path = os.path.join(path, sub_dir)
        else:
            path = os.path.join(path, sub)

    return path


def get_help(help=None):
    """ Method to get and read the help file."""

    if help:
        return help
    else:
        utils_file = os.path.abspath(__file__)
        help_path = dir_walk(utils_file, 2, ("help", "help.py"))
        with open(help_path, "r") as help_file:
            help = help_file.read()
        return help


def get_info(mop_item):
    info = OrderedDict(
        modo="{}.{}v{}".format(PLAT_SRV.AppVersionMajor(),
                               PLAT_SRV.AppVersionMinor(),
                               PLAT_SRV.AppVersionSP()),
        notes=get_tag(mop_item, "DESC"),
        message="",
        channels=get_formatted_channels(mop_item)
    )
    return json.dumps(info, indent=4)


def apply_preset(item, preset_info):
    """Wraps up everything needed to load a preset onto the active item.

    Args:
        item (lxu.object.Item): The item to assign the preset to.
        preset_info (dict): The json data to parse.
    """
    # Wrap all commands into a single undo stack.
    CMD_SRV.BlockBegin("Applying preset on: {}".format(item.Ident()), 0)
    preset_channels = preset_info.get("channels")
    preset_message = preset_info.get("message")
    user_choice = "no"
    if preset_channels:
        title = "Replace User Channels"
        message = ("Would you like to reset user channels?\n\n"
                   "Resetting channels will remove any existing channels\n"
                   "and add channels required for the preset.")
        user_choice = yesNo(title, message)
        if user_choice == "yes":
            clear_user_channels(item)
            add_user_channels(item.Ident(), preset_channels)
    if preset_message:
        # If there is a message, display it to the user.
        alert("Preset Info", preset_message)
    CMD_SRV.BlockEnd()
    return user_choice


def make_index(folder, files, message, preset=True, name=None):
    """ Method to generate the body of an index.xml for packaging example files.

    Args:
        folder (str): The name of the folder.
        files (list(str)): List of files in the folder.
        message (str): The message to display to the user after installing the lpk.
        preset (bool): If we are writing out a preset.
        name (str): The name of the preset.
    Returns:
        xml (str): the generated index.xml template.
    """
    # Header
    xml = "<?xml version=\"1.0\" encoding=\"utf-8\"?>"
    # Modo 10+
    xml += "\n<package version=\"1000\">"
    # No need to restart
    restart = "NO" if preset else "YES"
    xml += "\n\t<kit name=\"{}\" restart=\"{}\">".format(folder, restart)
    # For each file add target
    for file_name in files:
        preset = "presets" if preset else ""
        if preset:
            root = "/".join((folder, "presets", name, file_name))
        else:
            root = "/".join((folder, file_name))
        xml += "\n\t\t<source target=\"{}\">{}</source>".format(root, file_name)
    xml += ("\n\t</kit>\n\t<message button=\"Help\">{}</message>\n</package>".format(message))
    # Return Text
    return xml


# Channels
def clear_user_channels(item):
    # Drop All channels
    CHAN_SEL.drop()
    user_channels = []
    # Loop through all channels by name
    for channel in reversed(item.ChannelList()):
        # Convert channel name to index
        try:
            chan_id = item.ChannelLookup(channel)
        except LookupError:
            # Possibly leftover from gradient and no longer exists.
            # If name.X is removed name.Y and name.Z automatically go as well.
            continue
        try:
            # If the channel has a package it is not a userChannel
            item.ChannelPackage(chan_id)
        except LookupError:
            # If we get an error, the channel does not have
            # a package therefore it is a user channel
            channel_name = "{{{}:{}}}".format(item.Ident(), channel)
            # Sometimes the lx.command version does not work :(
            # lx.command("select.channel", channel=channel_name, mode="set")
            lx.eval("select.channel channel:{} mode:set".format(channel_name))
            # Deletion requires the channel to be selected. No way around this yet :(
            lx.command("channel.delete")


def add_user_channels(item_ident, channels):
    # prep all channels.
    for channel in channels:
        chan_data = channels.get(channel)
        chan_id = chan_data.get("type")
        chan_type = chan_data.get("type_name")
        chan_mode = chan_data.get("mode")
        chan_name = chan_data.get("name")

        # If the channel is just a single channel: i.e. (Float, Int)
        if chan_mode == "scalar":
            chan_value = chan_data.get("value")
            # Add the channel
            lx.command("channel.create", item=item_ident, name=channel, default=chan_value,
                       type=chan_type, mode=chan_mode, username=chan_name)
            # if channel is a value type, default value wont work
            if chan_type in ["intrange", "pattern", "string"]:
                lx.command("item.channel", item=item_ident, name=channel, value=chan_value)
            elif chan_type == "gradient":
                set_grad_keys(item_ident, channel, chan_value)
        else:
            # Add the vector channel
            lx.command("channel.create", item=item_ident, name=channel, type=chan_type,
                       mode=chan_mode, username=chan_name)
            # Channel is a vector channel so loop over all sub channels and set them individually.
            sub_channels = chan_data.get("channels", [])
            for sub_chan in sub_channels:
                sub_data = sub_channels.get(sub_chan)
                sub_value = sub_data.get("value")
                if chan_type == "gradient":
                    set_grad_keys(item_ident, sub_chan, sub_value)
                else:
                    lx.command("item.channel", item=item_ident, name=sub_chan, value=sub_value)


def get_formatted_channels(item, sub_value_only=True):
    """ Formats all channels in a given item.

    Args:
        item (lxu.object.Item): The item to get the channels from.
        sub_value_only (bool): If True, will only return the value from any sub channels.

    Returns:
        (dict): Formatted channel data
    """
    channels = OrderedDict()
    prev_chan = None
    vector_data = {}
    for chan in item.ChannelList():
        # Skip if the channel is in the bypass list.
        if chan in BYPASS_CHAN:
            continue
        # Get the channel index
        chan_idx = item.ChannelLookup(chan)
        # Get the vector mode: RGB, XYZ, scalar...
        vector_mode = int(item.ChannelVectorMode(chan_idx)[0])
        # Channel type: float, intrange, gradient...
        eval_type = item.ChannelEvalType(chan_idx)
        # Format the channel into  {item_id:channel_name}
        chan_name = "{{{}:{}}}".format(item.Ident(), chan)
        # Build the channel data.
        chan_data = OrderedDict(
            # Get the username of the channel (Not available in api)
            name=lx.eval("channel.username channel:{} username:?".format(chan_name)),
            index=chan_idx,
            type=item.ChannelType(chan_idx),
            mode_id=vector_mode,
            mode=CHAN_LOOKUP.get(vector_mode),
            type_name=TYPE_LOOKUP.get(eval_type, eval_type),
            value=get_channel(item, chan),
        )
        if chan.split(".")[0] == prev_chan:
            # Add to existing vector chan
            if sub_value_only:
                vector_data[chan] = {"value": chan_data.get("value")}
            else:
                vector_data[chan] = chan_data
            # Check if the prefix is the same.
            if chan[-1] == chan_data["mode"][-1]:
                # This is the last of the vector series, lets format a vector channel
                chan_data = {
                    "name": chan_data["name"],
                    "mode": chan_data["mode"],
                    "type": chan_data["type"],
                    "type_name": chan_data["type_name"],
                    "channels": deepcopy(vector_data),
                }
                channels[prev_chan] = deepcopy(chan_data)
        elif chan_data["mode_id"] != 0:
            # This is the first in a vector series
            vector_data = {}
            if sub_value_only:
                vector_data[chan] = {"value": chan_data.get("value")}
            else:
                vector_data[chan] = chan_data
        else:
            # We have moved on
            channels[chan] = chan_data
        prev_chan = chan.split(".")[0]
    return channels


def get_mesh_matrix(mesh_obj, time=0, world=False):
    """Extract the item from a mesh object and query the local or world matrix.

    Args:
        mesh_obj (lxu.object.Mesh): The mesh to extract the matrix from.
        time (float): The time to evaluate the matrix channel.
        world (bool): If true, returns world matrix else local.

    Returns:
        (lx.object.Matrix): The local or world matrix of the mesh item.
    """
    item = MESH_SRV.ItemFromMesh(mesh_obj)  # type: lxu.object.Item

    matrix_chan = "worldMatrix" if world else "localMatrix"
    matrix_id = item.ChannelLookup(matrix_chan)
    item.ReadEvaluated(time)
    matrix_raw = item.ChannelValue(matrix_id)
    return lx.object.Matrix(matrix_raw)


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
    mat4 = [[rot_matrix[0][0], rot_matrix[0][1], rot_matrix[0][2], 0.0],
            [rot_matrix[1][0], rot_matrix[1][1], rot_matrix[1][2], 0.0],
            [rot_matrix[2][0], rot_matrix[2][1], rot_matrix[2][2], 0.0],
            [position_vect[0], position_vect[1], position_vect[2], 1.0]]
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
    mat_size = len(matrix)
    mat_list = None

    if m_type == "column":
        if mat_size == 3:
            mat_list = [matrix[0][0], matrix[1][0], matrix[2][0],
                        matrix[0][1], matrix[1][1], matrix[2][1],
                        matrix[0][2], matrix[1][2], matrix[2][2]]
        elif mat_size == 4:
            mat_list = [matrix[0][0], matrix[1][0], matrix[2][0], matrix[3][0],
                        matrix[0][1], matrix[1][1], matrix[2][1], matrix[3][1],
                        matrix[0][2], matrix[1][2], matrix[2][2], matrix[3][2],
                        matrix[0][3], matrix[1][3], matrix[2][3], matrix[3][3]]

    elif m_type == "row":
        if mat_size == 3:
            mat_list = [matrix[0][0], matrix[0][1], matrix[0][2],
                        matrix[1][0], matrix[1][1], matrix[1][2],
                        matrix[2][0], matrix[2][1], matrix[2][2]]
        elif mat_size == 4:
            mat_list = [matrix[0][0], matrix[0][1], matrix[0][2], matrix[0][3],
                        matrix[1][0], matrix[1][1], matrix[1][2], matrix[1][3],
                        matrix[2][0], matrix[2][1], matrix[2][2], matrix[2][3],
                        matrix[3][0], matrix[3][1], matrix[3][2], matrix[3][3]]
    return mat_list


def list_to_mat(matrix_list, m_type="column"):
    """Method to convert a matrix set into a modo Matrix class

    Args:
        matrix_list: The incoming matrix ser
        m_type: THe type of incoming list, row or column

    Returns:
        (Matrix4 or Matrix3): The modo matrix item
    """
    mat_size = len(matrix_list)
    matrix = None
    if m_type == "column":
        if mat_size == 9:
            matrix = Matrix3([[matrix_list[0], matrix_list[3], matrix_list[6]],
                              [matrix_list[1], matrix_list[4], matrix_list[7]],
                              [matrix_list[2], matrix_list[5], matrix_list[8]]])
        elif mat_size == 16:
            matrix = Matrix4([[matrix_list[0], matrix_list[4], matrix_list[8], matrix_list[12]],
                              [matrix_list[1], matrix_list[5], matrix_list[9], matrix_list[13]],
                              [matrix_list[2], matrix_list[6], matrix_list[10], matrix_list[14]],
                              [matrix_list[3], matrix_list[7], matrix_list[11], matrix_list[15]]])
    if m_type == "row":
        if mat_size == 9:
            matrix = Matrix3([[matrix_list[0], matrix_list[1], matrix_list[2]],
                              [matrix_list[3], matrix_list[4], matrix_list[5]],
                              [matrix_list[6], matrix_list[7], matrix_list[8]]])
        elif mat_size == 16:
            matrix = Matrix4([[matrix_list[0], matrix_list[1], matrix_list[2], matrix_list[3]],
                              [matrix_list[4], matrix_list[5], matrix_list[6], matrix_list[7]],
                              [matrix_list[8], matrix_list[9], matrix_list[10], matrix_list[11]],
                              [matrix_list[12], matrix_list[13], matrix_list[14], matrix_list[15]]])
    return matrix


def invert_xform(matrix_list, as_list=True):
    """Method to invert the incoming matrix.

    Args:
        matrix_list (Martix3 list): The list format of a matrix3
        as_list (bool): Return as list or Matrix3

    Returns:
        mat3 (Matrix3 or list): The inverted matrix3
    """
    mat3 = Matrix3([[matrix_list[0], matrix_list[3], matrix_list[6]],
                    [matrix_list[1], matrix_list[4], matrix_list[7]],
                    [matrix_list[2], matrix_list[5], matrix_list[8]]])

    mat3.invert()
    if as_list:
        return [matrix_list[0], matrix_list[3], matrix_list[6],
                matrix_list[1], matrix_list[4], matrix_list[7],
                matrix_list[2], matrix_list[5], matrix_list[8]]
    else:
        return mat3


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
    if clamp:
        if invert:
            my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min
            my_value = (to_min - my_value) + to_max
        else:
            my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min

        return max(min(my_value, to_max), to_min)
    else:
        if invert:
            my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min
            my_value = (to_min - my_value) + to_max
        else:
            my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min

        return my_value


def lerpf(float_from, float_to, value):
    """ Method for linear interpolation between two floats.

    Args:
        float_from (float): Float from
        float_to (float): Float to
        value (float): Blend value between from and to

    Returns:
        (float): The interpolated value
    """
    return float_from * (1.0 - value) + float_to * value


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

    # Quaternion to return
    quat_m = Quaternion()

    # Calculate angle _a and _b.
    cos_half_theta = quat_a.w * quat_b.w + quat_a.x * quat_b.x + quat_a.y * quat_b.y + quat_a.z * quat_b.z

    # if _a==_b or _a=-_b then theta = 0 and we can return _a
    if abs(cos_half_theta) >= 1.0:
        quat_m.w = quat_a.w
        quat_m.x = quat_a.x
        quat_m.y = quat_a.y
        quat_m.z = quat_a.z
        return quat_m

    # Calculate temporary values.
    half_theta = math.acos(cos_half_theta)
    sin_half_theta = math.sqrt(1.0 - cos_half_theta * cos_half_theta)

    # if theta = 180 degrees then result is not fully defined
    # we could rotate around any axis normal to _a or _b
    # compare floating point absolute
    if math.fabs(sin_half_theta) < 0.001:
        quat_m.w = (quat_a.w * 0.5 + quat_b.w * 0.5)
        quat_m.x = (quat_a.x * 0.5 + quat_b.x * 0.5)
        quat_m.y = (quat_a.y * 0.5 + quat_b.y * 0.5)
        quat_m.z = (quat_a.z * 0.5 + quat_b.z * 0.5)
        return quat_m

    ratio_a = math.sin((1 - value) * half_theta) / sin_half_theta
    ratio_b = math.sin(value * half_theta) / sin_half_theta

    # Calculate the final Quaternion.
    quat_m.w = (quat_a.w * ratio_a + quat_b.w * ratio_b)
    quat_m.x = (quat_a.x * ratio_a + quat_b.x * ratio_b)
    quat_m.y = (quat_a.y * ratio_a + quat_b.y * ratio_b)
    quat_m.z = (quat_a.z * ratio_a + quat_b.z * ratio_b)

    return quat_m


# Item Helpers
def get_identity(lx_mesh):
    """ Method to return the item that an lx mesh is contained in.

    Args:
        lx_mesh: The lx.object.Mesh item

    Returns:
        (list): List that contains the items Ident and the items Unique Name
    """
    item = MESH_SRV.ItemFromMesh(lx_mesh)
    return [item.Ident(), item.UniqueName()]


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
    # if type change request
    if s_type:
        data_obj.setType(s_type)
    # If we are given a list.
    if isinstance(s_list, (list, tuple)):
        data_obj.setSize(len(s_list))
        data_obj.set(s_list)
    else:
        # If the incoming data is not a list, assume it's a single value.
        data_obj.setSize(1)
        data_obj.set([s_list])


def storage_obj(s_type, s_size=1):
    """ Method to create a new storage object. just a light wrapped around the existing way to
        maye it shorter to write.

    Args:
        s_type (str): The type of data being stored.
        s_size (int): The size of the storage object.

    Returns:
        storageObj (lx.object.storage): The storage object
    """
    # Create Storage
    return lx.object.storage(s_type, s_size)


def check_tags(item):
    """ Method to make sure that the DESC tag exist on the modo_item.

    Args:
        item (lxu.object.Item): THe item to check tags on.
    """
    # Get encoded tags
    probe("check_tags", "start item_type={} has_GetTag={}".format(type(item), hasattr(item, "GetTag")))
    desc_tag = lxu.lxID4("DESC")
    current = item.GetTag(desc_tag)
    probe("check_tags", "DESC current={!r}".format(current))
    if current is None:
        probe("check_tags", "creating DESC tag")
        tag = lx.object.StringTag(item)
        tag.Set(desc_tag, "")
        probe("check_tags", "DESC tag created")


def set_line(item_name, line):
    """ Method to set up the set line command

    Args:
        item_name (str): The ident of the current node.
        line (int): The line number to set the error.
    """
    lx.command("PythonMeshOpEditor.SetLine", meshOpID=item_name, lineID=line)


def set_tag(item, tag, value):
    """ Method to set the value of an items tag.

    Args:
        item (lxu.object.Item|str): The item to set the tag on.
        tag (str): The name of the tag.
        value (any): Value to set the tag to.
    """
    if isinstance(item, str):
        # If just a name was passed in, get the item.
        item = get_scene_item(item)
    if item:
        tag_id = lxu.lxID4(tag)
        tag = lx.object.StringTag(item)
        # Since we might be outside of a command lets wrap this up in its own command block.
        CMD_SRV.BlockBegin("Setting tag: {}".format(tag_id), 0)
        tag.Set(tag_id, str(value))
        CMD_SRV.BlockEnd()


def get_tag(item, tag):
    """ Method to get the tag from an item.

    Args:
        item (lxu.object.Item|str): The item to get the tag from.
        tag (str): The name of the tag to set.
    """
    if isinstance(item, str):
        # If just a name was passed in, get the item.
        item = get_scene_item(item)
    if item:
        tag_id = lxu.lxID4(tag)
        tag = lx.object.StringTag(item)
        return tag.Get(tag_id)


def get_mesh(item, write=False):
    """ Method to get a readable mesh item from the given item

    Args:
        item (lxu.object.Item): THe item to read the mesh from.
        write (bool): If we want a writable or readable mesh.

    Returns:
        (lxu.object.Mesh): The mesh that belongs to the item.
    """
    if item.TestType(MESH_TYPE):
        # Get the ChannelRead object
        chan_object = item.Context().Channels("setup", 0.0)
        if write:
            # Since we want to edit the mesh lets convert the ChannelRead to a ChannelWrite
            chan_object = lx.object.ChannelWrite(chan_object)
        # Get the index of the mesh channel so we can read/write from it
        mesh_channel = item.ChannelLookup(lx.symbol.sICHAN_MESH_MESH)
        # Get the value object from the channel, this will be an lx.object.Unknown
        mesh_value = chan_object.ValueObj(item, mesh_channel)
        # Since we have received an unknown we need to cast to a mesh type
        return lxu.object.Mesh(mesh_value)


def get_scene_item(name):
    """Gets the item from the scene based off of the name.

    Args:
        name (str): The name or ident of the item.

    Returns:
        (lx.object.Item): The item if found.
    """
    scene = SCENE_SEL.current()
    try:
        return scene.ItemLookup(name)
    except LookupError:
        return None


def get_selected_mop(last=True):
    """Returns selected pymops.

    Args:
        last (bool): If true, only return the last selected item.

    Returns:
        (lxu.object.Item): The selected meshop.
    """
    items = []
    for item in ITEM_SEL.current():
        if item.Type() == PYMOP_TYPE:
            items.append(item)
    if items:
        if last:
            return items[-1]
        else:
            return items


def get_channel(item, channel):
    """ Method to get the value of a channel from an item.

    Args:
        item (lxu.object.item): Item to get the channel from.
        channel (str): Name of the channel to read.

    Returns:
        (any): Value of the channel.
    """
    item.ReadAction("edit")
    item.ReadEvaluated(0.0)
    chan_id = item.ChannelLookup(channel)
    value = item.ChannelValue(chan_id)
    # Check if value is Matrix or Quaternion
    chan_type = item.ChannelEvalType(chan_id)
    if chan_type == "matrix4":
        value = lx.object.Matrix(value).Get4()
    elif chan_type == "quaternion":
        value = lx.object.Quaternion(value).GetAngleAxis()
    elif chan_type in ("+intrange", "+pattern"):
        # Get the channel representation rather than the value itself.
        value = lx.eval("item.channel name:{} item:{} value:?".format(channel, item.Ident()))
    elif chan_type == "gradstack":
        value = get_grad_keys(item, chan_id)
    elif chan_type == "none":
        # This may be a divider object
        value = None
    else:
        value = item.ChannelValue(chan_id)

    return value


def get_grad_keys(item, grad_chan):
    # Generate an read object.
    read_obj = item.Context().Channels("setup", 0)
    envelope_obj = read_obj.Envelope(item, grad_chan)
    keyframe_obj = envelope_obj.Enumerator()  # type: lx.object.Keyframe
    key_data = []
    # Get the first key
    keyframe_obj.First()
    key_data.append({"time": keyframe_obj.GetTime(),
                     "value": keyframe_obj.GetValueF(lx.symbol.iENVSIDE_BOTH)})
    while True:
        try:
            keyframe_obj.Next()
            key_data.append({"time": keyframe_obj.GetTime(),
                             "value": keyframe_obj.GetValueF(lx.symbol.iENVSIDE_BOTH)})
        except LookupError:
            break

    return key_data


def set_grad_keys(item, grad_chan, key_data):
    # If just given the items name, get the item from the scene.
    if isinstance(item, str):
        item = get_scene_item(item)
    # Generate an write object.
    read_obj = lx.object.ChannelWrite(item.Context().Channels("setup", 0))
    # Get the Gradient channel.
    channel_id = item.ChannelLookup(grad_chan)
    # Get the Envelope that contains all the key information.
    envelope_obj = read_obj.Envelope(item, channel_id)  # type: lxu.object.Envelope
    # Get the Keyframe object from the envelope.
    keyframe_obj = envelope_obj.Enumerator()  # type: lx.object.Keyframe
    # Since we might be outside of a command lets wrap this up in its own command block to be safe.
    CMD_SRV.BlockBegin("Setting gradient on: {}".format(item.Ident()), 0)
    for key in key_data:
        keyframe_obj.AddF(key.get("time"), key.get("value"))
    CMD_SRV.BlockEnd()


def get_range(int_range):
    """Extracts the integers from an int range.

    Args:
        int_range (lx.object.IntRange):

    Returns:
        (list): The int range as a list.
    """
    range_list = []
    range_app = range_list.append

    try:
        range_app(int_range.First())
    except RuntimeError:
        return range_list
    while True:
        try:
            range_app(int_range.Next())
        except RuntimeError:
            return range_list


def set_channel(item: lxu.object.Item, channel: str, value: Any) -> None:
    """Sets a channel value on an item.

    Args:
        item: Item to set the channel on
        channel: Name of the channel to set
        value: Value to set the channel to
    """
    # Determine action layer based on value type
    action = (
        lx.symbol.s_ACTIONLAYER_SETUP if isinstance(value, str)
        else lx.symbol.s_ACTIONLAYER_EDIT
    )

    # Get channel write interface
    channel_read = item.Context().Channels(action, 0.0)
    channel_write = lx.object.ChannelWrite(channel_read)

    # Get channel index
    channel_index = item.ChannelLookup(channel)

    # Use command block for setting channel
    CMD_SRV.BlockBegin(f"Setting channel: {channel} to {value}", 0)

    if isinstance(value, str):
        channel_write.String(item, channel_index, value)
    elif isinstance(value, (bool, int)):
        channel_write.Integer(item, channel_index, value)
    elif isinstance(value, float):
        channel_write.Double(item, channel_index, value)

    CMD_SRV.BlockEnd()


def set_unknown_chan(item, channel, value):
    """ Method to set the channel on an item in which you dont know the value type.

   Args:
       item (lxu.object.Item): Item to set the channel on.
       channel (str): Name of the channel to set.
       value (any): Value to set the channel to.
   """
    # Since we might be outside of a command lets wrap this up in its own command block to be safe.
    CMD_SRV.BlockBegin("Setting channel: {} to {}".format(channel, value), 0)
    action = "setup" if isinstance(value, str) else "edit"
    item.WriteAction(action)
    chan_id = item.ChannelLookup(channel)
    item.SetChannel(chan_id, value)
    # Wrap up the Command Block
    CMD_SRV.BlockEnd()


def parse_error(error):
    """Parse the traceback to get the line error.

    Args:
        error (str): The Traceback code.

    Returns:
        (int): The line that is has an error.
    """
    # Find the error that contains {file "pymop", line}
    pattern = re.compile("(?<=File \"pymop\", line )(.*)(?=,)")
    errors = re.findall(pattern, error)
    # If we find a match get the value that is after line.
    if len(errors) >= 1:
        # Make sure its a digit
        if error[0].isalnum():
            return int(errors[0])
    return 0


def get_code_block(line: int, code: List[str]) -> str:
    """Extract the current, previous and next line of code where the error occurred.

    Args:
        line: The line number where the error occurred
        code: List of code lines

    Returns:
        The formatted code block showing context around the error
    """
    lines = []

    # Add previous line if it exists
    if line - 2 >= 0:
        lines.append(f"   {line-1}| {code[line-2]}")

    # Add error line with marker
    lines.append(f">{line}| {code[line-1]}")

    # Add next line if it exists
    if line + 1 <= len(code):
        lines.append(f"   {line+1}| {code[line]}")

    return "\n".join(lines)