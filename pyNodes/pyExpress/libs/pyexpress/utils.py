import lx
import lxu


# Diction User Channels
FLOAT_CHAN = ["float", "distance", "percent", "angle", "light", "time", "speed",
              "force", "mass", "acceleration", "fpixel", "focallength", "color1"]
INT_CHAN = ["integer", "pixel", "boolean", "axis"]
STR_CHAN = ["string"]


def set_tag(item, tag, value):
    """Method to set the value of an items tag.

    Args:
        item (lxu.object.Item): The item to set the tag on.
        tag (str): The name of the tag.
        value (any): Value to set the tag to.
    """
    if item:
        tagID = lxu.lxID4(tag)
        tag = lx.object.StringTag(item)
        tag.Set(tagID, str(value))


def get_tag(item, tag):
    """Method to get the tag from an item.

    Args:
        item (lxu.object.Item): The item to get the tag from.
        tag (str): The name of the tag to set.
    """
    if item:
        tagID = lxu.lxID4(tag)
        tag = lx.object.StringTag(item)
        return tag.Get(tagID)


def check_tags(item):
    """Method to make sure that the necessary tags exist on the item.

    Args:
        item (lxu.object.Item): THe item to check tags on.
    """
    # Get encoded tags
    for tag in ["ERRO", "DESC", "UINP", "UOUT"]:
        tag_name = lxu.lxID4(tag)
        if item.GetTag(tag_name) is None:
            tag_obj = lx.object.StringTag(item)
            tag_obj.Set(tag_name, "")


def update_meta(meta, item):

    inputs = get_tag(item, "UINP").split(",")
    outputs = get_tag(item, "UOUT").split(",")

    meta.update_inputs(inputs)
    meta.update_outputs(outputs)
