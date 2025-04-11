from copy import deepcopy
import lx
import lxifc


class ParticleSoup(lxifc.TriangleSoup):
    """A Triangle Soup object lets you sample attributes of verts and triangles on surfaces."""

    def __init__(self, surface: lx.object.Unknown):
        """We need to first initialize a Tableau service to get the TableauVertex object.

        Notes:
            This will allow us to read the attributes of each vertex from the tableau. To do this,
            we need to add the features we are interested in to the TableauVertex object.

        Args:
            surface (Unknown): The TableauSurface.
        """
        self.seg_type = None
        self.ptcl_sym = lx.symbol.iTBLX_PARTICLES
        # Create list for all particle data
        self.particles = []
        # Initialize our storage value. We will use this offset to read the data in the Tableau.
        self.storage_size = 0
        # Initialize the Tableau service
        self.tab_srv = lx.service.Tableau()
        # Get the TableauVertex object
        self.tab_vert = self.tab_srv.AllocVertex()  # type: lx.object.TableauVertex
        # Initialize the Vertex Feature service
        self.feature_srv = lx.service.VertexFeature()
        # Convert the incoming surface into a Tableau
        self.surf = lx.object.TableauSurface(surface)
        # Create a dictionary to hold all features and data.
        self.features = {}
        # Extract the existing features from the surface.
        self.extract_features()

    def extract_features(self) -> None:
        """ Loops over the features that exist in the surface item and formats the data to contain
            all necessary data to extract the data from the storage object.
        """
        # Loop over all features from the incoming surface.
        for i in range(self.surf.FeatureCount(self.ptcl_sym)):
            feature = self.surf.FeatureByIndex(self.ptcl_sym, i)  # type: str
            # Add feature to Tableau Vertex
            idx = self.tab_vert.AddFeature(self.ptcl_sym, feature)
            # Extract info from feature.
            off = self.tab_vert.Lookup(self.ptcl_sym, feature)
            ident = self.feature_srv.Lookup(self.ptcl_sym, feature)
            size = self.feature_srv.Dimension(ident)
            # Set feature data
            self.features[feature] = {"offset": off, "size": size, "index": idx, "ident": ident}
            # Update the storage size.
            self.storage_size += size

    def Sample(self) -> None:
        """Added method to handle calling the Sample method outside this class.

        Notes:
            When we have a connected schematic item we will need to sample the surface os a tableau.
            Before we can sample the surface we must first check to see if any of the requested
            features are in the surface.
        """
        self.surf.SetVertex(self.tab_vert)
        try:
            # check if the surface contains a bounds
            bounds = self.surf.Bound()
        except (AttributeError, NotImplementedError):
            # It is possible custom plugins might not implement a Bounds, so we might need to
            # pass in a really big bounding box.
            bounds = ((-999, -999, -999), (999, 999, 999))
        except Exception as e:
            # If we get here, the error is unexpected, print it out.
            print("Bounds Error:", e)
        finally:
            # Lastly, lets sample the particles.
            self.surf.Sample(bounds, 1, self)

    def soup_Segment(self, seg_id: int, seg_type: int) -> bool:
        """This is called before each segment is iterated over.

        Notes:
            We use this to skip over segment types we are not interested in. For this case we are
            only interested in (Particles) and so we return true if the segment type is POINT. The
            Soup object will them pass the storage data for the segment to the soup_Vertex method.

        Args:
            seg_id (int): The id of the current segment.
            seg_type (int): Type of segment the current iteration is on.

        Returns:
            (bool): True if segment is a point else False
        """
        self.seg_type = seg_type
        return seg_type == lx.symbol.iTBLX_SEG_POINT

    def soup_Vertex(self, storage_obj: lx.object.storage) -> bool:
        """This gets called for every vertex in a segment.

        Notes:
            The incoming storage object is just a large array with all the requested data bundled
            together. We will use the features offsets and size to extract the values' data.

        Args:
            storage_obj (lx.object.storage): List of data in the tableau segment.

        Returns:
            (bool): True if successfully read data else False.
        """
        # Make sure we are only operating on points.
        if self.seg_type != lx.symbol.iTBLX_SEG_POINT:
            return True
        # Update the storage size and type.
        storage_obj.setType("f")
        storage_obj.setSize(self.storage_size)
        ptcl_data = {}
        for feature in self.features:  # type: dict
            data = self.features.get(feature)  # type: dict
            # Get the value from the array
            # offset |-- size ---|
            # [n, n, n, n, n, n, n, n, n]
            ptcl_data[feature] = storage_obj.get()[data["offset"]:data["offset"] + data["size"]]
        # Add to our particles list, this will be the list that will be accessible to the operators.
        self.particles.append(deepcopy(ptcl_data))
        # Clear the potentially large temp dataset.
        ptcl_data = None
        return True

    def soup_Polygon(self, v0, v1, v2) -> bool:
        """This gets called for every triangle in a segment.

        Notes:
            Since we are only interested in points for now, we just pass True

        Args:
            v0 (int): Index of vert 0.
            v1 (int): Index of vert 1.
            v2 (int): Index of vert 2.

        Returns:
            (bool): Success or Fail
        """
        return True
