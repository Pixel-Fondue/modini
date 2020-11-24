import lx
import lxifc

PTCL_TBLX = lx.symbol.iTBLX_PARTICLES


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
        self.tab_vert = self.tab_srv.AllocVertex()
        # Add features we are interested in and store their id
        self.ptcl_id = self.tab_vert.AddFeature(PTCL_TBLX, lx.symbol.sTBLX_PARTICLE_ID)
        self.ptcl_pos = self.tab_vert.AddFeature(PTCL_TBLX, lx.symbol.sTBLX_PARTICLE_POS)
        self.ptcl_xfrm = self.tab_vert.AddFeature(PTCL_TBLX, lx.symbol.sTBLX_PARTICLE_XFRM)
        self.ptcl_item = self.tab_vert.AddFeature(PTCL_TBLX, lx.symbol.sTBLX_PARTICLE_ITEM)
        self.ptcl_age = self.tab_vert.AddFeature(PTCL_TBLX, lx.symbol.sTBLX_PARTICLE_AGE)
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
        for feature_idx in (self.ptcl_id, self.ptcl_pos, self.ptcl_xfrm, self.ptcl_item,
                            self.ptcl_age):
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
        tab_surface.SetVertex(self.tab_vert)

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
            storage (lx.object.Storage): List of data in the tableau segment.

        Returns:
            (bool): Successfully read data.
        """
        storage.setType("f")
        storage.setSize(15)
        ptcl_data = {}
        offset = 0
        if storage.size() > 0:
            if self.has_id:
                ptcl_data["ID"] = storage[offset]
                offset += 1
            if self.has_pos:
                ptcl_data["POS"] = (storage[offset], storage[offset + 1], storage[offset + 2])
                offset += 3
            if self.has_xfrm:
                ptcl_data["XFRM"] = (storage[offset + 0], storage[offset + 3], storage[offset + 6],
                                     storage[offset + 1], storage[offset + 4], storage[offset + 7],
                                     storage[offset + 2], storage[offset + 5], storage[offset + 8])
                offset += 9
            if self.has_item:
                ptcl_data["ITEM"] = storage[offset]
                offset += 1
            if self.has_age:
                ptcl_data["AGE"] = storage[offset]
                offset += 1

            self.particles.append(ptcl_data)
        return True

    def soup_Polygon(self, v0, v1, v2):
        """ This gets called for every triangle in a segment. Since we are only interested in points
            for now. We just pass True

        Args:
            v0 (int): Index of vert 0.
            v1 (int): Index of vert 1.
            v2 (int): Index of vert 2.

        Returns:
            (bool): Success or Fail
        """
        return True
