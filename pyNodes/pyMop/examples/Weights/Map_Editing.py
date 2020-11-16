# get user channels
locPos = userVectorChannels("pointPos", "XYZ")
# Create Storage Objects
float_storage = lx.object.storage("f", 1)
vector_storage = lx.object.storage("f", 3)

colorA = userVectorChannels("colorA", "RGB")
colorB = userVectorChannels("colorB", "RGB")

# Create RGB Map
colorMapID = mapObj.New(lx.symbol.i_VMAP_RGB, "Color_mOp")
# Create Weight Map
weightMapID = mapObj.New(lx.symbol.i_VMAP_WEIGHT, "Map_mOp")

for pInd in range(meshObj.PointCount()):
    pointObj.SelectByIndex(pInd)
    # Get the current point position
    pPos = pointObj.Pos()
    # Get the Distance between the point an locator
    dist = Vector3(pPos).distanceBetweenPoints(locPos)
    # Remap the value
    remapVal = remap(dist, 0, 1, 0, 1, clamp=True, invert=True)
    # Set remapped weight value
    float_storage.set([remapVal])
    pointObj.SetMapValue(weightMapID, float_storage)
    # Set lerp input RGB color
    vector_storage.set(colorA.lerp(colorB, remapVal))
    pointObj.SetMapValue(colorMapID, vector_storage)
