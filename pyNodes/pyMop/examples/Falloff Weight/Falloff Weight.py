# Get First Falloff Item
falloff = falloffList[1]
# Loop Through all points
for point in xrange(meshObj.PointCount()):
	# Select Point
	pointObj.SelectByIndex(point)
	# Get Position as Vector
	pPos = modo.Vector3(pointObj.Pos())
	# Get Faloff weight and 1.0
	weight = falloff.WeightF(pPos) + 1.0
	# Multioply Positon and weight
	pointObj.SetPos(pPos * weight)