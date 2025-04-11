import lx
import lxifc


class PyMopPointVisitor(lxifc.Visitor):
    """Visitor object that is set up for iterating over an lx.object.Point object.

    Notes:
        For each point in the mesh or selection, vis_Evaluate() gets called.
    """

    def __init__(self, point: lx.object.Point, init_extra: str = None, eval_extra: str = None):
        """Initialization of the PyMop Point Visitor.

        Args:
            point (lx.object.Point): The point object to iterate over.
            init_extra (str): The extra attributes to initialize.
            eval_extra (str): The extra attributes to evaluate.
        """
        self.eval_extra = eval_extra
        self.point = point
        self.point_count = 0
        self.point_idx = []
        self.app_idx = self.point_idx.append
        self.point_id = []
        self.app_id = self.point_id.append
        if init_extra:
            # If extra data is coming in, lets evaluate it as if it was written here.
            exec(init_extra)

    def vis_Evaluate(self) -> None:
        """This method evaluates for every incoming point."""
        # Get the index of the current point
        point_idx = self.point.Index()
        # Get the index of the current point (Unique)
        point_id = self.point.ID()
        self.point_count += 1
        self.app_idx(point_idx)
        self.app_id(point_id)
        if self.eval_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec(self.eval_extra)


class PyMopPolyVisitor(lxifc.Visitor):
    """ Visitor object that is set up for iterating over an lx.object.Polygon object."""

    def __init__(self, poly: lx.object.Polygon, init_extra: str = None, eval_extra: str = None) -> None:
        """Prepare the visitor prior to iteration.

        Args:
            poly: The point object to iterate over.
            init_extra: The extra attributes to initialize.
            eval_extra: The extra attributes to evaluate.
        """
        self.eval_extra = eval_extra
        self.poly = poly
        self.poly_count = 0
        self.poly_idx = []
        self.app_idx = self.poly_idx.append
        self.poly_id = []
        self.app_id = self.poly_id.append
        if init_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec(init_extra)

    def vis_Evaluate(self) -> None:
        """ This method evaluates for every incoming visit.

        Note:
            For this case for every polygon in the polygon object.
        """
        # Get the index of the current polygon
        poly_idx = self.poly.Index()
        # Get the ID of the current polygon (Unique)
        poly_id = self.poly.ID()
        self.poly_count += 1
        self.app_idx(poly_idx)
        self.app_id(poly_id)
        if self.eval_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec(self.eval_extra)


class PyMopEdgeVisitor(lxifc.Visitor):
    """Visitor object that is set up for iterating over an lx.object.Point object."""

    def __init__(self, edge: lx.object.Edge, init_extra: str = None, eval_extra: str = None) -> None:
        """Prepare the visitor prior to iteration.

        Args:
            edge: The point object to iterate over.
            init_extra: The extra attributes to initialize.
            eval_extra: The extra attributes to evaluate.
        """
        self.eval_extra = eval_extra
        self.edge = edge
        self.edge_count = 0
        self.edge_verts = []
        self.app_verts = self.edge_verts.append
        self.edge_polys = []
        self.app_polys = self.edge_polys.append
        self.edge_idx = []
        self.app_idx = self.edge_idx.append
        self.edge_id = []
        self.app_id = self.edge_idx.append
        if init_extra:
            # If extra data is coming in, lets evaluate it as if it was written here.
            exec(init_extra)

    def vis_Evaluate(self) -> None:
        """This method evaluates for every incoming visit.

        Note:
            For this case for every point in the point object.
        """
        # Get the index of the current point
        point_idx = self.edge.Index()
        # Get the index of the current point (Unique)
        point_id = self.edge.ID()
        self.edge_count += 1
        self.app_idx(point_idx)
        self.app_id(point_id)
        self.app_verts(self.edge.Endpoints())
        self.app_polys([self.edge.PolygonByIndex(i) for i in range(self.edge.PolygonCount())])
        if self.eval_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec(self.eval_extra)


class PyMopMapVisitor(lxifc.Visitor):
    """Visitor object that is set up for iterating over an lx.object.MeshMap object.

    Note:
        For each map on the item, vis_Evaluate() gets called.
    """

    def __init__(self, map_item: lx.object.MeshMap, init_extra: str = None, eval_extra: str = None) -> None:
        """ Prepare the visitor prior to iteration.

        Args:
            map_item: The map object to iterate over.
            init_extra: The extra attributes to initialize.
            eval_extra: The extra attributes to evaluate.
        """
        self.eval_extra = eval_extra
        self.map = map_item
        self.map_count = 0
        self.map_name = []
        self.app_name = self.map_name.append
        self.map_id = []
        self.app_id = self.map_id.append
        self.map_type = []
        self.app_type = self.map_type.append
        if init_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec(init_extra)

    def vis_Evaluate(self):
        """This method evaluates for every incoming visit.

        Note:
            For this case for every map in the map object.
        """
        # Get the type of the current map
        map_type = self.map.Type()
        # Get the ID of the current map (unique)
        map_id = self.map.ID()
        # Get the name of the current map
        map_name = self.map.Name()
        self.map_count += 1
        self.app_name(map_name)
        self.app_type(map_type)
        self.app_id(map_id)
        if self.eval_extra:
            # If extra data is coming in, lets evaluate as if it was written here.
            exec(self.eval_extra)


class PyMopVisitor(lxifc.Visitor):
    """Generic visitor object that is set up for iterating over any lx.object.item object."""

    def __init__(self, item: lx.object.Item, init_extra=None, eval_extra=None):
        """ Generic visitor object that is set up for iterating over any lx.object that contains an
        iterator. For each item in the iterator, vis_Evaluate() gets called.

        Args:
            item (lx.object.Item): The item in which the iteration is occurring.
            init_extra (str): The extra attributes to initialize.
            eval_extra (str): The extra attributes to evaluate.
        """
        self.item = item
        self.eval_extra = eval_extra
        if init_extra:
            exec(init_extra)

    def vis_Evaluate(self):
        """ This method evaluates for every incoming visit.

        Note:
            For this case for every item in the objects iterator.
        """
        if self.eval_extra:
            exec(self.eval_extra)
