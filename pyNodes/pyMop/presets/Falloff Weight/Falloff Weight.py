# Get First Falloff Item
falloff = falloffList[1]
# Loop Through all points
for point in range(meshObj.PointCount()):
    # Select Point
    pointObj.SelectByIndex(point)
    # Get Position as Vector
    pPos = Vector3(pointObj.Pos())
    # Get Falloff weight and 1.0
    weight = falloff.WeightF(pPos) + 1.0
    # Multiply position and weight
    pointObj.SetPos(pPos * weight)
