# python
import os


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

