# python
import os, math
import modo, lx, lxu, lxifc
import lxu.attributes
from modo import constants as c
from modo import Vector3
import traceback
import PySide
import CustomClasses

# from CustomClasses import*

SERVER_NAME = "modini.pyMeshOp"
VALUE_NAME = "myStringValue"
sATTR_CODE = "pythonCode"
iATTR_EXEC = "pythonExecute"

SCHEM_MESH_GRAPH = "pyMOpMeshes"
SCHEM_MESH_NAME = "Mesh Inputs"
SCHEM_CURV_GRAPH = "pyMOpCurves"
SCHEM_CURV_NAME = "Curve Inputs"
SCHEM_PTCL_GRAPH = "pyMOpParticles"
SCHEM_PTCL_NAME = "Particle Inputs"
SCHEM_FALL_GRAPH = "pyMOpFalloffs"
SCHEM_FALL_NAME = "Falloff Inputs"

iIO_BYTE_READ = 1024
READ = lx.symbol.fECHAN_READ
WRITE = lx.symbol.fECHAN_WRITE

# Load in Custom Classes
try:
    CCFile = CustomClasses.__file__[:-1]
    with open(CCFile, 'r') as CC:
        CCData = CC.read()
    # Execute code from Class in this file
    exec CCData
except Exception as e:
    print e.message, e.args


class pyMopPointVisitor(lxifc.Visitor):
    def __init__(self, point, init_extra="", eval_extra=""):
        self.evalExtra = eval_extra
        self.point = point
        self.pCount = 0
        self.pointIndex = []
        self.pointID = []
        if init_extra != "":
            exec init_extra

    def vis_Evaluate(self):
        pIndex = self.point.Index()
        pID = self.point.ID()
        self.pCount += 1
        self.pointIndex.append(pIndex)
        self.pointID.append(pID)
        if self.evalExtra != "":
            exec self.evalExtra


class pyMopPolyVisitor(lxifc.Visitor):
    def __init__(self, poly, init_extra="", eval_extra=""):
        self.evalExtra = eval_extra
        self.poly = poly
        self.pCount = 0
        self.polyIndex = []
        self.polyID = []
        if init_extra != "":
            exec init_extra

    def vis_Evaluate(self):
        pIndex = self.poly.Index()
        pID = self.poly.ID()
        self.pCount += 1
        self.polyIndex.append(pIndex)
        self.polyID.append(pID)
        if self.evalExtra != "":
            exec self.evalExtra


class pyMopMapVisitor(lxifc.Visitor):
    def __init__(self, map_item, init_extra="", eval_extra=""):
        self.evalExtra = eval_extra
        self.map = map_item
        self.mCount = 0
        self.mapName = []
        self.mapID = []
        self.mapType = []
        if init_extra != "":
            exec init_extra

    def vis_Evaluate(self):
        mType = self.map.Type()
        mID = self.map.ID()
        mName = self.map.Name()
        self.mCount += 1
        self.mapName.append(mName)
        self.mapType.append(mType)
        self.mapID.append(mID)
        if self.evalExtra != "":
            exec self.evalExtra


class pyMopVisitor(lxifc.Visitor):
    def __init__(self, item, init_extra="", eval_extra=""):
        self.evalExtra = eval_extra
        if init_extra != "":
            exec init_extra

    def vis_Evaluate(self):

        if self.evalExtra != "":
            exec self.eval_extra


class ParticleSoup(lxifc.TriangleSoup):
    # Triangle Soup objects let you implement a custom "Sample"
    # method which you can use to read attributes from a surface.

    def __init__(self):
        # In the constructor we need to allocate a vertex description
        # object, which allows us to ask a surface about specific features.
        # We add the features we want (ID and position, here) and store
        # the vDesc as a member variable for our object.

        self.tSrv = lx.service.Tableau()
        self.vDesc = self.tSrv.AllocVertex()
        self.i_ID = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_ID)
        self.i_POS = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_POS)
        self.i_XFRM = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES,
                                            lx.symbol.sTBLX_PARTICLE_XFRM)
        self.i_ITEM = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES,
                                            lx.symbol.sTBLX_PARTICLE_ITEM)
        self.i_AGE = self.vDesc.AddFeature(lx.symbol.iTBLX_PARTICLES, lx.symbol.sTBLX_PARTICLE_AGE)
        self.particles = []
        self.hasID = False
        self.hasPOS = False
        self.hasXFRM = False
        self.hasITEM = False
        self.hasAGE = False

    def soup_Segment(self, seg_id, seg_type):
        # Segment tells us what kind of thing the current segment of the surface is (points,
        # lines, triangles) and we decided if we want to inspect it (through the Vertex/Polygon
        # Methods) by returning True or False.

        if seg_type == lx.symbol.iTBLX_SEG_POINT:
            return True

        return False

    def soup_Vertex(self, strObj):
        # Vertex gets called with a storage object containing the requested information about a
        # point (or particle). We need to tell the storage object what type of data (float) it
        # has and how big (4, 1 float for ID, 3 floats for position xyz) it is before we inspect
        # its data. If the surface we're sampling has ID and position attributes, we read them
        # into a dict and add that dict to a list of particles.

        strObj.setType('f')
        strObj.setSize(15)
        pDict = {}
        dataOffset = 0
        if strObj.size() > 0:
            if self.hasID:
                pDict['ID'] = strObj[dataOffset]
                dataOffset += 1
            if self.hasPOS:
                pDict['POS'] = (strObj[dataOffset], strObj[dataOffset + 1], strObj[dataOffset + 2])
                dataOffset += 3
            if self.hasXFRM:
                pDict['XFRM'] = [strObj[dataOffset + 0], strObj[dataOffset + 3],
                                 strObj[dataOffset + 6],
                                 strObj[dataOffset + 1], strObj[dataOffset + 4],
                                 strObj[dataOffset + 7],
                                 strObj[dataOffset + 2], strObj[dataOffset + 5],
                                 strObj[dataOffset + 8]]
                dataOffset += 9
            if self.hasITEM:
                pDict['ITEM'] = strObj[dataOffset]
                dataOffset += 1
            if self.hasAGE:
                pDict['AGE'] = strObj[dataOffset]
                dataOffset += 1

            self.particles.append(pDict)
        return True

    def soup_Polygon(self, v0, v1, v2):
        # If you don't implement polygon, you'll hit problems with plugin surfaces.  We don't
        # actually need any info about them here, though, so we just return True.

        return True

    def Sample(self, tabSrf):
        # This is not inherited, but always uniquely made by the plugin author. We need to take a
        # TableauSurface object, find out if it has the features we're interested in, and then
        # give it our Vertex Description object. Finally we call its "Sample" function with the
        # bounding box, scale, and this triangle soup object (self).

        # Figure out what features this particle source has
        for i in range(tabSrf.FeatureCount(lx.symbol.iTBLX_PARTICLES)):
            feature = tabSrf.FeatureByIndex(lx.symbol.iTBLX_PARTICLES, i)
            if feature == lx.symbol.sTBLX_PARTICLE_ID:
                self.hasID = True
            elif feature == lx.symbol.sTBLX_PARTICLE_POS:
                self.hasPOS = True
            elif feature == lx.symbol.sTBLX_PARTICLE_XFRM:
                self.hasXFRM = True
            elif feature == lx.symbol.sTBLX_PARTICLE_ITEM:
                self.hasITEM = True
            elif feature == lx.symbol.sTBLX_PARTICLE_AGE:
                self.hasAGE = True

        # Sample this guy
        tabSrf.SetVertex(self.vDesc)

        # Plugins might not implement a "Bounds" object, so we just pass
        # a really big bounding box (two tuples of min and max) in.
        tabSrf.Sample(((-999.0, -999.0, -999.0), (999.0, 999.0, 999.0)), 1.0, self)


class Instance(lxifc.PackageInstance):
    pass


# Set up Schematics
class SchematicMeshInputs(lxifc.SchematicConnection):

    def __init__(self):
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):

        item = lx.object.Item(item)

        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            return lx.symbol.fSCON_ORDERED

        else:
            return 0

    def schm_AllowConnect(self, item_from, item_to):

        mesh_type = self.scn_svc.ItemTypeLookup(lx.symbol.sITYPE_MESH)
        item_from = lx.object.Item(item_from)

        if item_from.TestType(mesh_type):
            return True

        return False

    def schm_GraphName(self):
        return SCHEM_MESH_GRAPH


class SchematicCurveInputs(lxifc.SchematicConnection):
    def __init__(self):
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):

        item = lx.object.Item(item)

        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            # return lx.symbol.fSCON_SINGLE
            return lx.symbol.fSCON_ORDERED

        else:
            return 0

    def schm_AllowConnect(self, item_from, item_to):

        mesh_type = self.scn_svc.ItemTypeLookup(lx.symbol.sITYPE_MESH)
        item_from = lx.object.Item(item_from)

        # make sure item is of mesh type
        if item_from.TestType(mesh_type):
            # test for curves
            generator = modo.Mesh(item_from).geometry.polygons.iterCurves()
            # sum all items in generator
            if sum(1 for _ in generator) > 0:
                return True

        return False

    def schm_GraphName(self):
        return SCHEM_CURV_GRAPH


class SchematicFalloffInputs(lxifc.SchematicConnection):
    def __init__(self):
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):

        item = lx.object.Item(item)

        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            # return lx.symbol.fSCON_SINGLE
            return lx.symbol.fSCON_ORDERED

        else:
            return 0

    def schm_AllowConnect(self, item_from, item_to):

        falloff_type = self.scn_svc.ItemTypeLookup(lx.symbol.sITYPE_FALLOFF)
        item_from = lx.object.Item(item_from)

        # make sure item is of falloff type
        if item_from.TestType(falloff_type):
            return True

        return False

    def schm_GraphName(self):
        return SCHEM_FALL_GRAPH


class SchematicParticleInputs(lxifc.SchematicConnection):

    def __init__(self):
        self.scn_svc = lx.service.Scene()

    def schm_ItemFlags(self, item):
        item = lx.object.Item(item)
        if item.Type() == self.scn_svc.ItemTypeLookup(SERVER_NAME):
            return lx.symbol.fSCON_ORDERED
        return 0

    def schm_AllowConnect(self, item_from, item_to):

        # create particle item
        particleItem = lx.object.ParticleItem()
        # test if item can be set
        if particleItem.set(item_from):
            return True
        return False

    def schm_GraphName(self):
        return SCHEM_PTCL_GRAPH


class Package(lxifc.Package, lxifc.ChannelUI):

    def pkg_SetupChannels(self, addChan):
        addChan = lxu.object.AddChannel(addChan)

        # Add toggle to enable/disable code execution
        addChan.NewChannel(iATTR_EXEC, lx.symbol.sTYPE_BOOLEAN)
        addChan.SetDefault(0, 0)

    def pkg_TestInterface(self, guid):
        return lx.service.GUID().Compare(guid, lx.symbol.u_PACKAGEINSTANCE) == 0

    def pkg_Attach(self):
        return Instance()


class pyMeshOperation(lxifc.MeshOperation, lxu.attributes.DynamicAttributes):

    def __init__(self):
        lxu.attributes.DynamicAttributes.__init__(self)
        self._pythonCode = ""

        self.OkEval = True

    def getIdentity(self, mesh):
        meshService = lx.service.Mesh()

        item = meshService.ItemFromMesh(mesh)

        return [item.Ident(), item.UniqueName()]

    def makeTransform(self, rotMat, posVect):
        # Load the matrix3 into the matrix4 list and add position
        mat4 = [[rotMat[0][0], rotMat[0][1], rotMat[0][2], 0],
                [rotMat[1][0], rotMat[1][1], rotMat[1][2], 0],
                [rotMat[2][0], rotMat[2][1], rotMat[2][2], 0],
                [posVect[0], posVect[1], posVect[2], 0]]
        # Cast list into matrix4
        return modo.Matrix4(mat4)

    def setStorage(self, storageObj, list, type=''):
        # if type change request
        if type != '':
            storageObj.setType(type)

        storageObj.setSize(len(list))
        storageObj.set(list)

    def storageObject(self, Type, Size=1):
        # Create Storage
        storageObj = lx.object.storage(Type, Size)

        return storageObj

    def userVectorChannels(self, chanName, type='XYZ'):
        userChan = self.channelDict
        if len(type) == 3:
            return Vector3(userChan[chanName + '.' + type[0]],
                           userChan[chanName + '.' + type[1]],
                           userChan[chanName + '.' + type[2]])
        else:
            chanList = []
            chanAppend = chanList.append
            for char in type:
                chanAppend(userChan[chanName + '.' + char])
            return chanList

    def MatrixToList(self, Matrix, type='column'):
        MatSize = len(Matrix)

        if type == 'column':
            if MatSize == 3:
                MatList = [Matrix[0][0], Matrix[1][0], Matrix[2][0],
                           Matrix[0][1], Matrix[1][1], Matrix[2][1],
                           Matrix[0][2], Matrix[1][2], Matrix[2][2]]
            elif MatSize == 4:
                MatList = [Matrix[0][0], Matrix[1][0], Matrix[2][0], Matrix[3][0],
                           Matrix[0][1], Matrix[1][1], Matrix[2][1], Matrix[3][1],
                           Matrix[0][2], Matrix[1][2], Matrix[2][2], Matrix[3][2],
                           Matrix[0][3], Matrix[1][3], Matrix[2][3], Matrix[3][3]]

        elif type == 'row':
            if MatSize == 3:
                MatList = [Matrix[0][0], Matrix[0][1], Matrix[0][2],
                           Matrix[1][0], Matrix[1][1], Matrix[1][2],
                           Matrix[2][0], Matrix[2][1], Matrix[2][2]]
            elif MatSize == 4:
                MatList = [Matrix[0][0], Matrix[0][1], Matrix[0][2], Matrix[0][3],
                           Matrix[1][0], Matrix[1][1], Matrix[1][2], Matrix[1][3],
                           Matrix[2][0], Matrix[2][1], Matrix[2][2], Matrix[2][3],
                           Matrix[3][0], Matrix[3][1], Matrix[3][2], Matrix[3][3]]
        return MatList

    def listToMat(self, matrixList, type='column'):
        MatSize = len(matrixList)
        if type == 'column':
            if MatSize == 9:
                Matrix = modo.Matrix3([[matrixList[0], matrixList[3], matrixList[6]],
                                       [matrixList[1], matrixList[4], matrixList[7]],
                                       [matrixList[2], matrixList[5], matrixList[8]]])
            elif MatSize == 16:
                Matrix = modo.Matrix4(
                    [[matrixList[0], matrixList[4], matrixList[8], matrixList[12]],
                     [matrixList[1], matrixList[5], matrixList[9], matrixList[13]],
                     [matrixList[2], matrixList[6], matrixList[10], matrixList[14]],
                     [matrixList[3], matrixList[7], matrixList[11], matrixList[15]]])
        if type == 'row':
            if MatSize == 9:
                Matrix = modo.Matrix3([[matrixList[0], matrixList[1], matrixList[2]],
                                       [matrixList[3], matrixList[4], matrixList[5]],
                                       [matrixList[6], matrixList[7], matrixList[8]]])
            elif MatSize == 16:
                Matrix = modo.Matrix4([[matrixList[0], matrixList[1], matrixList[2], matrixList[3]],
                                       [matrixList[4], matrixList[5], matrixList[6], matrixList[7]],
                                       [matrixList[8], matrixList[9], matrixList[10],
                                        matrixList[11]],
                                       [matrixList[12], matrixList[13], matrixList[14],
                                        matrixList[15]]])
        return Matrix

    def lerpf(self, a, b, t):
        return a * (1 - t) + b * t

    def quatslerp(self, qa, qb, t):
        # http://www.euclideanspace.com/maths/algebra/realNormedAlgebra/quaternions/slerp/index.htm
        # quaternion to return
        qm = modo.Quaternion()

        # Calculate angle between them.
        cosHalfTheta = qa.w * qb.w + qa.x * qb.x + qa.y * qb.y + qa.z * qb.z

        # if qa=qb or qa=-qb then theta = 0 and we can return qa
        if abs(cosHalfTheta) >= 1.0:
            qm.w = qa.w
            qm.x = qa.x
            qm.y = qa.y
            qm.z = qa.z
            return qm

        # Calculate temporary values.
        halfTheta = math.acos(cosHalfTheta);
        sinHalfTheta = math.sqrt(1.0 - cosHalfTheta * cosHalfTheta)
        # if theta = 180 degrees then result is not fully defined
        # we could rotate around any axis normal to qa or qb
        if math.fabs(sinHalfTheta) < 0.001:  # fabs is floating point absolute
            qm.w = (qa.w * 0.5 + qb.w * 0.5)
            qm.x = (qa.x * 0.5 + qb.x * 0.5)
            qm.y = (qa.y * 0.5 + qb.y * 0.5)
            qm.z = (qa.z * 0.5 + qb.z * 0.5)
            return qm

        ratioA = math.sin((1 - t) * halfTheta) / sinHalfTheta
        ratioB = math.sin(t * halfTheta) / sinHalfTheta;
        # calculate Quaternion.
        qm.w = (qa.w * ratioA + qb.w * ratioB)
        qm.x = (qa.x * ratioA + qb.x * ratioB)
        qm.y = (qa.y * ratioA + qb.y * ratioB)
        qm.z = (qa.z * ratioA + qb.z * ratioB)
        return qm

    @staticmethod
    def remap(value, to_min, to_max, from_min, from_max, clamp=False, invert=False):
        if clamp:
            if invert:
                my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min
                my_value = (to_min - my_value) + to_max
            else:
                my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min

            return max(min(my_value, to_max), to_min)
        else:
            if invert:
                my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min
                my_value = (to_min - my_value) + to_max
            else:
                my_value = (to_max - to_min) * (value - from_min) / (from_max - from_min) + to_min

            return my_value

    def invertXform(self, matrixList, asList=True):
        mat3 = modo.Matrix3([[matrixList[0], matrixList[3], matrixList[6]],
                             [matrixList[1], matrixList[4], matrixList[7]],
                             [matrixList[2], matrixList[5], matrixList[8]]])

        mat3.invert()
        if asList:
            return [matrixList[0], matrixList[3], matrixList[6],
                    matrixList[1], matrixList[4], matrixList[7],
                    matrixList[2], matrixList[5], matrixList[8]]
        else:
            return mat3

    def setLine(self, itemName, line):
        tops = PySide.QtGui.QApplication.topLevelWidgets()
        for top in tops:
            if top.windowTitle() == "PyMOp Editor: " + itemName:
                child = top.children()[2]
                childCnt = len(child.children())
                if childCnt > 1:
                    editor = child.children()[1]
                elif childCnt == 1:
                    editor = child.children()[0]
                if childCnt >= 1:
                    editor._errorLine = int(line)
                    editor.highlightErrorLine()

    def mop_Evaluate(self, mesh, type, mode):
        meshObj = lx.object.Mesh(mesh)

        execPython = self._pythonCode
        executable = self._pythonExecute

        # prep for code tag
        # Get meshop Item to read tag
        MOP_Ident = lx.object.Item(self._item).Ident()
        MOP_Item = modo.Item(MOP_Ident)

        if not MOP_Item.hasTag('DESC'):  # Tag: CODE
            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag(MOP_Item)
            tag.Set(tagID, '')
        else:
            execPython = MOP_Item.readTag('DESC')

        # Create Pre Definitions
        polyObj = lx.object.Polygon(meshObj.PolygonAccessor())
        pointObj = lx.object.Point(meshObj.PointAccessor())
        mapObj = lx.object.MeshMap(meshObj.MeshMapAccessor())
        # Initialize Visitors
        pointVisitorObj = pyMopPointVisitor
        polyVisitorObj = pyMopPolyVisitor
        mapVisitorObj = pyMopMapVisitor
        visitorObj = pyMopVisitor
        # self
        scene = self._scene
        meshList = self.meshList
        curveList = self.curveList
        falloffList = self.falloffList
        particleList = self.particleList
        userChannels = self.channelDict
        userVectorChannels = self.userVectorChannels
        getIdent = self.getIdentity
        storageObj = self.storageObject
        setStorage = self.setStorage
        remap = self.remap
        invertXform = self.invertXform
        makeTransform = self.makeTransform
        Time = self._Time
        listToMat = self.listToMat
        quatslerp = self.quatslerp
        MatrixToList = self.MatrixToList
        lerpf = self.lerpf

        if len(execPython) > 0:
            # if executable is enabled place code here and execute
            if executable and self.OkEval:
                try:
                    exec execPython

                    meshObj.SetMeshEdits(lx.symbol.f_MESHEDIT_GEOMETRY)
                    # meshObj.SetMeshEdits(lx.symbol.f_MESHEDIT_MAP_UV)
                    # meshObj.SetMeshEdits(lx.symbol.f_MESHEDIT_POL_TAGS)
                    self.setLine(MOP_Item.name, 0)

                except:
                    # lx.out( traceback.format_exc() )
                    try:
                        ErrLine = False
                        tracebackLine = ''
                        tracebackInt = 0
                        tracebackText = traceback.format_exc()
                        tracebackMsg = []

                        for line in tracebackText.split('\n'):
                            if not ErrLine:
                                if 'File "<string>", line' in line:
                                    tracebackLine = line.split(', ')[1]
                                    tracebackInt = int(tracebackLine.split(' ')[1])
                                    ErrLine = True
                            else:
                                tracebackMsg.append(line)

                        lx.out('Error in ' + tracebackLine + ' on "' + MOP_Item.name + '"')
                        lx.out('\n'.join(tracebackMsg))

                        # prep Error tag
                        self.setLine(MOP_Item.name, tracebackInt)
                    except:
                        pass  # lx.out( traceback.format_exc() )

            elif not self.OkEval:
                lx.out('Somthing is horribly wrong...')

    def mop_SetTransform(self, matrix):
        self.InputMeshMatrix = matrix


class pyMopModifier(lxifc.Modifier):
    def __init__(self, item, eval):
        self._attr = lx.object.Attributes(eval)
        self._eval = lx.object.Evaluation(eval)
        self.eval = eval
        self._ptclSrv = lx.service.Particle()
        self._item = item
        self._time_index = self._eval.ReadTime()
        self._scene = lx.object.Item(item).Context()

        # Tag information
        MOP_Ident = lx.object.Item(self._item).Ident()
        MOP_Item = modo.Item(MOP_Ident)
        if not MOP_Item.hasTag('DESC'):  # Tag: CODE
            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag(MOP_Item)
            tag.Set(tagID, '')
        if not MOP_Item.hasTag('ERRO'):
            tagErroID = lxu.lxID4('ERRO')
            tagErro = lx.object.StringTag(MOP_Item)
            tagErro.Set(tagErroID, str(0))

        # Mesh inputs
        self.meshCount = 0
        self.meshIndexList = []
        meshIndexAppend = self.meshIndexList.append
        # Curve inputs
        self.curveCount = 0
        self.curveIndexList = []
        curveIndexAppend = self.curveIndexList.append
        # particle inputs
        self.particleCount = 0
        self.ptclIndexList = []
        ptclIndexAppend = self.ptclIndexList.append
        self.ptclItemList = []
        ptclItemAppend = self.ptclItemList.append
        # Falloff inputs
        self.falloffCount = 0
        self.falloffIndexList = []
        falloffIndexAppend = self.falloffIndexList.append

        # Mesh Output
        self._output_index = self._eval.AddChannelName(item, lx.symbol.sICHAN_MESHOP_OBJ,
                                                       lx.symbol.fECHAN_WRITE)

        # User Values
        self._pythonExecute_index = self._eval.AddChannelName(item, iATTR_EXEC,
                                                              lx.symbol.fECHAN_READ)

        # User Channels
        self.chanCount = 0
        self.uChanIndexList = []
        uCahnIndexAppend = self.uChanIndexList.append
        particleDict = {}

        # Schematic mesh inputs
        self.meshGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_MESH_GRAPH))
        for meshGraphID in xrange(self.meshGraphs.RevCount(item)):
            # get mesh graph
            meshGraph = self.meshGraphs.RevByIndex(item, meshGraphID)
            # add the meshGraphs index to a list
            meshIndexAppend(self._eval.AddChannelName(meshGraph, lx.symbol.sICHAN_MESH_MESH,
                                                      lx.symbol.fECHAN_READ))
            # Increment mesh count
            self.meshCount += 1

        # Schematic curve inputs
        self.curveGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_CURV_GRAPH))
        for curveGraphID in xrange(self.curveGraphs.RevCount(item)):
            # get curve graph
            crvGraph = self.curveGraphs.RevByIndex(item, curveGraphID)
            # add the curveGraphs index to a list
            curveIndexAppend(self._eval.AddChannelName(crvGraph, lx.symbol.sICHAN_MESH_CURVE_GROUP,
                                                       lx.symbol.fECHAN_READ))
            # increment curve count
            self.curveCount += 1

        # Schematic falloff inputs
        self.falloffGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_FALL_GRAPH))
        for falloffGraphID in xrange(self.falloffGraphs.RevCount(item)):
            # get curve graph
            fallGraph = self.falloffGraphs.RevByIndex(item, falloffGraphID)
            # add the curveGraphs index to a list
            falloffIndexAppend(
                self._eval.AddChannelName(fallGraph, lx.symbol.sICHAN_FALLOFF_FALLOFF,
                                          lx.symbol.fECHAN_READ))
            # increment curve count
            self.falloffCount += 1

        # Schematic particle inputs
        self.ptclGraphs = lx.object.ItemGraph(self._scene.GraphLookup(SCHEM_PTCL_GRAPH))
        for ptclGraphID in xrange(self.ptclGraphs.RevCount(item)):
            # get particle item
            self.ptclGraph = self.ptclGraphs.RevByIndex(item, ptclGraphID)
            ParticleItem = lx.object.ParticleItem(self.ptclGraph)
            if ParticleItem.test():
                # ParticleItem.Prepare(eval)
                prepID = ParticleItem.Prepare(self._eval)
                # print prepID
                ptclItemAppend(ParticleItem)
                # particleDict[ptclGraphID] = ParticleItem
                ptclIndexAppend(int(prepID))
                # increment particle count
                self.particleCount += 1

        # User Channels
        bypassList = ['meshOpObj', 'enable', 'selectionType', 'pythonCode', 'pythonExecute',
                      'useWorldXfrm']
        # get the meshOp item and loop through all userChannels
        lxObject = lx.object.Item(item)
        for chanID in xrange(lxObject.ChannelCount()):
            chanSymbol = lxObject.ChannelEvalType(chanID)
            chanName = lxObject.ChannelName(chanID)
            chanType = lxObject.ChannelType(chanID)
            try:
                chanStorage = lxObject.ChannelStorageType(chanID)
            except:
                chanStorage = None

            if chanName not in bypassList:
                # [index, symbol, name ]
                uCahnIndexAppend(
                    [self._eval.AddChannelName(item, chanName, lx.symbol.fECHAN_READ), chanSymbol,
                     chanName, chanStorage, chanType])

            # Increment channel count
            self.chanCount += 1

    def mod_Test(self, item, index):
        # Check to see if any channels have been added/removed

        lxObject = lx.object.Item(item)
        stayedTheSame = True

        if self.meshGraphs.RevCount(item) != self.meshCount:
            stayedTheSame = False
        elif self.curveGraphs.RevCount(item) != self.curveCount:
            stayedTheSame = False
        elif self.ptclGraphs.RevCount(item) != self.particleCount:
            stayedTheSame = False
        elif self.falloffGraphs.RevCount(item) != self.falloffCount:
            stayedTheSame = False
        elif lxObject.ChannelCount() != self.chanCount:
            stayedTheSame = False

        return stayedTheSame

    def mod_Evaluate(self):
        # initialize the meshOp and pass all channels
        meshOp = pyMeshOperation()

        # This is the mesh that will be edited (Geometry) input
        val_ref = lx.object.ValueReference(self._attr.Value(self._output_index, 1))
        val_ref.SetObject(meshOp)

        # Default Values
        meshOp._Time = self._attr.GetFlt(self._time_index)
        meshOp._item = self._item
        meshOp._scene = self._scene

        # User Values
        meshOp._pythonExecute = self._attr.GetFlt(self._pythonExecute_index)
        meshOp.channelDict = {}
        # List objects for Mesh inputs
        meshOp.meshList = []
        meshListAppend = meshOp.meshList.append
        # List objects for Curve inputs
        meshOp.curveList = []
        curveListAppend = meshOp.curveList.append
        # List objects for Falloff inputs
        meshOp.falloffList = []
        falloffListAppend = meshOp.falloffList.append
        # List objects for Particle inputs
        meshOp.particleList = []
        ParticleListAppend = meshOp.particleList.append

        # Schematic mesh inputs
        for meshGraphIndex in self.meshIndexList:
            # get mesh object
            mesh_filter = lx.object.MeshFilter(self._attr.Value(meshGraphIndex, 0))
            # cast into mesh and add to list
            meshListAppend(lx.object.Mesh(mesh_filter.Generate()))

        # Schematic curve inputs
        for curveGraphIndex in self.curveIndexList:
            # Get curve object
            curve_graph = lx.object.ValueReference(self._attr.Value(curveGraphIndex, 0))
            # cast into CurveGroup and add to list
            curveListAppend(lx.object.CurveGroup(curve_graph.GetObject()))

        # Schematic falloff inputs
        for falloffGraphIndex in self.falloffIndexList:
            # Get falloff object
            falloff_graph = lx.object.ValueReference(self._attr.Value(falloffGraphIndex, 0))
            # cast into CurveGroup and add to list
            falloffListAppend(lx.object.Falloff(falloff_graph.GetObject()))

        # Schematic particle inputs
        for i, ptclItem in enumerate(self.ptclItemList):
            # Evaluate the particle item
            ptclEval = ptclItem.Evaluate(self._attr, self.ptclIndexList[i])
            # cast evaluation into a tableau
            tabSrf = lx.object.TableauSurface(ptclEval)
            # initialize a particle soup
            pSoup = ParticleSoup()
            # use the soup to sample the tableau
            pSoup.Sample(tabSrf)
            # add the sampled particles to a list
            ParticleListAppend(pSoup.particles)

        # User Channels
        floatList = ['float', 'distance', 'percent', 'angle', 'light', 'time', 'speed',
                     'force', 'mass', 'acceleration', 'fpixel', 'focallength', 'color1']
        intList = ['integer', 'pixel', 'boolean', 'axis']
        strList = ['string']

        for channel in self.uChanIndexList:
            # List: [index, symbol, name, storage, type ]
            if channel[1] in floatList:
                meshOp.channelDict[channel[2]] = self._attr.GetFlt(channel[0])
            elif channel[1] in intList:
                meshOp.channelDict[channel[2]] = self._attr.GetInt(channel[0])
            elif channel[1] in strList:
                meshOp.channelDict[channel[2]] = self._attr.GetString(channel[0])
            elif channel[1] == 'matrix4':
                meshOp.channelDict[channel[2]] = lx.object.Matrix(self._attr.Value(channel[0], 0))
            elif channel[1] == 'quaternion':
                meshOp.channelDict[channel[2]] = lx.object.Quaternion(
                    self._attr.Value(channel[0], 0))


class pyMopServer(lxifc.EvalModifier):
    # This provides methods for creating modifier instances which operate on specific channels.
    def __init__(self):
        # Get the scene service
        scn_svc = lx.service.Scene()
        # Get the item type of the meshOp
        self.itemType = scn_svc.ItemTypeLookup(SERVER_NAME)

    def eval_Reset(self, scene):
        # Set the modifier class to the given scene, and reset the count of key channels for the
        # Next() method.
        self.scene = lx.object.Scene(scene)
        self.index = 0
        self.count = self.scene.ItemCount(self.itemType)

    def eval_Next(self):
        # Returns the item and index for the next key channel for this modifier in the current
        # scene. If the last one has already been read, this method returns null.
        if self.index >= self.count:
            return 0, 0
        # Get the item by its index
        item = self.scene.ItemByIndex(self.itemType, self.index)
        self.index += 1

        return item, 0

    def eval_Alloc(self, item, index, eval):
        # The eval object allows the instance to create references to the channels it wants to be
        # able to read and write, and to cache the attributes interface needed to read their
        # values during evaluation.
        return pyMopModifier(item, eval)


# Give your schematic blessings

tags = {lx.symbol.sSRV_USERNAME: SCHEM_MESH_NAME}
lx.bless(SchematicMeshInputs, SCHEM_MESH_GRAPH, tags)

tags = {lx.symbol.sSRV_USERNAME: SCHEM_CURV_NAME}
lx.bless(SchematicCurveInputs, SCHEM_CURV_GRAPH, tags)

tags = {lx.symbol.sSRV_USERNAME: SCHEM_FALL_NAME}
lx.bless(SchematicFalloffInputs, SCHEM_FALL_GRAPH, tags)

tags = {lx.symbol.sSRV_USERNAME: SCHEM_PTCL_NAME}
lx.bless(SchematicParticleInputs, SCHEM_PTCL_GRAPH, tags)

# __ bless the meshOp __

# Add all schematic graphs to a list
graphList = [SCHEM_MESH_GRAPH, SCHEM_CURV_GRAPH, SCHEM_FALL_GRAPH, SCHEM_PTCL_GRAPH]

# When adding graphs to the node a modifier server need the list to be joined by a space " "
tags = {lx.symbol.sMOD_TYPELIST: SERVER_NAME,
        lx.symbol.sMOD_GRAPHLIST: ' '.join(graphList)}
lx.bless(pyMopServer, SERVER_NAME, tags)

# When adding graphs to the node a package need the list to be joined by a semicolon ";"
tags = {lx.symbol.sPKG_SUPERTYPE: lx.symbol.sITYPE_MESHOP,
        lx.symbol.sPKG_GRAPHS: ';'.join(graphList)}
lx.bless(Package, SERVER_NAME, tags)
