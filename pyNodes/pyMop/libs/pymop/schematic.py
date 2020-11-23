import lxifc
import lx
import lxu

from pymop import preferences as prefs
from pymop import utils

MESH_SRV = lx.service.Mesh()
SCENE_SRV = lxu.service.Scene()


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

        if item.Type() == self.scn_svc.ItemTypeLookup(prefs.SERVER_NAME):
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
        return prefs.SCHEM_MESH_GRAPH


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

        if item.Type() == self.scn_svc.ItemTypeLookup(prefs.SERVER_NAME):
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
        # Cast the COM object into an lx object
        item_from = lxu.object.Item(item_from)

        # Test to see if this item_from is a mesh type.
        mesh = utils.get_mesh(item_from)
        if mesh:
            # Get the curve group from the mesh.
            curve = MESH_SRV.CurveGroupFromMesh(mesh, utils.IDENTITY)
            # Cast unknown into curve Group
            curve_grp = lx.object.CurveGroup(curve)
            # Check the count of curves.
            return curve_grp.Count() > 0
        # If no curves are found, show the link as red and disallow the connection.
        return False

    def schm_GraphName(self):
        """ The name of the internal graph """
        return prefs.SCHEM_CURV_GRAPH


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

        if item.Type() == self.scn_svc.ItemTypeLookup(prefs.SERVER_NAME):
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
        return prefs.SCHEM_FALL_GRAPH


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
        if item.Type() == self.scn_svc.ItemTypeLookup(prefs.SERVER_NAME):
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
        particle_item = lx.object.ParticleItem()
        # test if item can be set
        if particle_item.set(item_from):
            return True
        return False

    def schm_GraphName(self):
        """ The name of the internal graph """
        return prefs.SCHEM_PTCL_GRAPH


def bless_schematics():
    # Give your schematic blessings. This will initialize the graphs in mod and allow them to be
    # added to the custom node via the lx.symbol.sMOD_GRAPHLIST tag.
    tags = {lx.symbol.sSRV_USERNAME: prefs.SCHEM_MESH_NAME}
    lx.bless(SchematicMeshInputs, prefs.SCHEM_MESH_GRAPH, tags)

    tags = {lx.symbol.sSRV_USERNAME: prefs.SCHEM_CURV_NAME}
    lx.bless(SchematicCurveInputs, prefs.SCHEM_CURV_GRAPH, tags)

    tags = {lx.symbol.sSRV_USERNAME: prefs.SCHEM_FALL_NAME}
    lx.bless(SchematicFalloffInputs, prefs.SCHEM_FALL_GRAPH, tags)

    tags = {lx.symbol.sSRV_USERNAME: prefs.SCHEM_PTCL_NAME}
    lx.bless(SchematicParticleInputs, prefs.SCHEM_PTCL_GRAPH, tags)

    # Add all schematic graphs to a list and return it
    return (prefs.SCHEM_MESH_GRAPH, prefs.SCHEM_CURV_GRAPH, prefs.SCHEM_FALL_GRAPH,
            prefs.SCHEM_PTCL_GRAPH)
