"""Where the rows lay what they make: the folder of this run. And what is kept of the chosen picture, where this merge is another one."""
import os
D = os.environ['REMAKE_WORK'] + '/'


def kept(name):
    """The path of a map of the chosen picture, or None: on the merge that the picture was chosen from the hand's own rules hold, and no map is laid."""
    f = D + 'chosen-' + name
    return f if os.path.exists(f) else None
