# python
points_storage = lx.object.storage('p', 3)

# Initialize pointVisitor (For selections)
polyVis = polyVisitorObj(polyObj)
polyObj.Enumerate(mode, polyVis, 0)
plyIndex = polyVis.poly_id

for poly in plyIndex:
    # select poly
    polyObj.Select(int(poly))
    # Get poly verts
    vertList = []
    for vIndex in range(polyObj.VertexCount()):
        pointObj.SelectPolygonVertex(poly, vIndex)
        vertList.append(pointObj.ID())
    # Store Vert ID's
    setStorage(points_storage, vertList)
    # Update polygon vertex list
    polyObj.SetVertexList(points_storage, len(vertList), True)
