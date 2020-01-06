# python
import os, math, traceback
import modo, lx, lxu, lxifc
from modo import constants as c
from modo import Vector3
import traceback, time, PySide

SERVER_NAME = "modini.pyExpress"
SCHEM_MESH_GRAPH = "pyExpMeshes"

SCHEM_MESH_NAME = "Mesh Inputs"

LOG_NAME = "pyExpress"
MSG_INFO = lx.symbol.e_INFO
MSG_WARNING = lx.symbol.e_WARNING
MSG_ERROR = lx.symbol.e_FAILED

iATTR_EXEC = "pythonExecute"
iATTR_OUT = "pyFloatOut"
iATTR_OUTLIST = "pyUserOutputs"


class Instance(lxifc.PackageInstance):
    pass


class metaObject(object):

    def __init__(self):

        self.ChannelList = []
        self.PopList = []
        self.OutputList = []
        self.OutputDict = {}
        self.InputList = []
        self.InputDict = {}
        self.WorkingItems = []

        self.current_item = None


class ExpressLog(object):
    # Use this for outputing to the Event Log using a specifiv system
    def __init__(self):
        self._logService = lx.service.Log()
        self._logSystem = self._logService.SubSystemLookup(LOG_NAME)
        self._lastEntry = None
        self._parentEntry = None

    def out(self, messageString, messageType=MSG_INFO):

        if type(messageString) != type("S"):
            messageString = str(messageString)

        entry = self._logService.CreateEntryMessage(messageType, messageString)
        self._lastEntry = entry
        if self._parentEntry is not None:
            self._parentEntry.AddEntry(entry)
        else:
            self._logSystem.AddEntry(entry)

    def startChildEntries(self):
        self._parentEntry = self._lastEntry

    def stopChildEntries(self):
        self._parentEntry = None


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

        if item_from.TestType(mesh_type) == True:
            return True

        return False

    def schm_GraphName(self):

        return SCHEM_MESH_GRAPH


class pyChanModPackage(lxifc.Package, lxifc.ChannelUI):

    def __init__(self, meta):
        self.srvGUID = lx.service.GUID()
        self.logSystem = ExpressLog()
        self.meta = meta
        self.printNames = False
        self.chan_increment = 0
        self.bypassList = ['meshOpObj', 'enable', 'selectionType', 'pythonCode', 'pythonExecute',
                           'useWorldXfrm', iATTR_EXEC, 'draw']

    def pkg_SetupChannels(self, addChan):

        self.addChan = lxu.object.AddChannel(addChan)

        # Add toggle to enable/disable
        self.addChan.NewChannel(iATTR_EXEC, lx.symbol.sTYPE_BOOLEAN)
        self.addChan.SetDefault(0, 0)

        self.addChan.NewChannel(iATTR_OUT, lx.symbol.sTYPE_FLOAT)
        self.addChan.SetDefault(0.0, 0)

    def pkg_TestInterface(self, guid):
        return self.srvGUID.Compare(guid, lx.symbol.u_PACKAGEINSTANCE) == 0

    def pkg_Attach(self):
        return Instance()

    def cui_Enabled(self, channelName, msg, item, chanRead):
        # self.logSystem.out("chan enabled")
        lxItem = lx.object.Item(item)
        modoItem = modo.Item(lxItem)

        if modoItem.id not in self.meta.WorkingItems:
            self.meta.WorkingItems.append(modoItem.id)

    def cui_UIHints(self, name, cHints):
        print name
        # Bypass channel if in bypass list
        if name not in self.bypassList:
            # self.logSystem.out('ChannelName: '+name)
            # Get  UIHints object
            hints = lx.object.UIHints(cHints)

            # Set Input values for each input
            if name in self.meta.InputList:
                hints.ChannelFlags(
                    lx.symbol.fUIHINTCHAN_INPUT_ONLY | lx.symbol.fUIHINTCHAN_SUGGESTED)
            # Set Output values for each output
            elif name in self.meta.OutputList:
                hints.ChannelFlags(
                    lx.symbol.fUIHINTCHAN_OUTPUT_ONLY | lx.symbol.fUIHINTCHAN_SUGGESTED)

            if len(self.meta.PopList) > 0:
                self.meta.PopList.pop()
        # self.logSystem.out(self.meta.PopList.pop())

        if len(self.meta.PopList) == 0:
            # Reset list
            self.meta.PopList = self.meta.ChannelList[:]


class pyChanModModifier(lxifc.Modifier):

    def __init__(self, item, eval, meta):
        # Initialize Dynamic Attributes into the modifier
        lxu.attributes.DynamicAttributes.__init__(self)

        self.logSystem = ExpressLog()
        self.outputLog = self.logSystem.out
        self.meta = meta
        # User Channels
        self.channelDict = {}
        self.outputDict = {}

        # Diction User Channels
        self.floatList = ['float', 'distance', 'percent', 'angle', 'light', 'time', 'speed',
                          'force', 'mass', 'acceleration', 'fpixel', 'focallength', 'color1']
        self.intList = ['integer', 'pixel', 'boolean', 'axis']
        self.strList = ['string']

        self.uChanInList = []
        self.uCahnInAppend = self.uChanInList.append
        self.uChanOutList = []
        self.uCahnOutAppend = self.uChanOutList.append
        self.userOuts = ''
        self.userIns = ''

        self._attr = lx.object.Attributes(eval)
        self._eval = lx.object.Evaluation(eval)
        self.eval = eval
        self._item = item
        self.item = lx.object.Item(item)
        self._time_index = self._eval.ReadTime()
        self._scene = self.item.Context()

        # Tag information
        self.MOD_Ident = self.item.Ident()
        self.MOD_Item = modo.Item(self.MOD_Ident)
        if not self.MOD_Item.hasTag('DESC'):  # Tag: CODE
            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag(self.MOD_Item)
            tag.Set(tagID, '')
        if not self.MOD_Item.hasTag('ERRO'):
            tagErroID = lxu.lxID4('ERRO')
            tagErro = lx.object.StringTag(self.MOD_Item)
            tagErro.Set(tagErroID, str(0))
        if not self.MOD_Item.hasTag('UOUT'):
            tagOutID = lxu.lxID4('UOUT')
            tagOut = lx.object.StringTag(self.MOD_Item)
            tagOut.Set(tagOutID, '')
        else:
            self.userOuts = self.MOD_Item.readTag('UOUT').split(',')
            # self.meta.OutputList = self.userOuts
            for userOut in self.userOuts:
                if userOut not in self.meta.OutputList:
                    self.meta.OutputList.append(userOut)

            self.meta.OutputDict[self.MOD_Item.id] = self.userOuts

        if not self.MOD_Item.hasTag('UINP'):
            tagInID = lxu.lxID4('UINP')
            tagIn = lx.object.StringTag(self.MOD_Item)
            tagIn.Set(tagInID, '')
        else:
            self.userIns = self.MOD_Item.readTag('UINP').split(',')
            # self.meta.InputList = self.userIns
            for userIn in self.userIns:
                if userIn not in self.meta.InputList:
                    self.meta.InputList.append(userIn)

            self.meta.InputDict[self.MOD_Item.id] = self.userIns

        # Mesh inputs
        self.meshCount = 0
        self.meshIndexList = []
        meshIndexAppend = self.meshIndexList.append

        # User Values
        # self._output_index		= self._eval.AddChannelName(self.item, iATTR_OUT,	lx.symbol.fECHAN_WRITE)
        self._enableOp_index = self._eval.AddChannelName(self.item, iATTR_EXEC,
                                                         lx.symbol.fECHAN_READ)
        self.meta.OutputList.append(iATTR_OUT)
        # self._userOutputR_index	= self._eval.AddChannelName(self.item, iATTR_OUTLIST,	lx.symbol.fECHAN_READ)
        # self.meta.OutputList = self._attr.GetString(self._userOutputR_index)

        # self._userOutputW_index	= self._eval.AddChannelName(self.item, iATTR_OUTLIST,	lx.symbol.fECHAN_WRITE)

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

        # Prepare User Channels
        # 'pythonExecute',
        bypassList = ['meshOpObj', 'enable', 'selectionType', 'pythonCode', 'pythonExecute',
                      'useWorldXfrm', iATTR_EXEC, 'draw']
        for chanID in xrange(self.item.ChannelCount()):
            chanSymbol = self.item.ChannelEvalType(chanID)
            chanName = self.item.ChannelName(chanID)
            chanType = self.item.ChannelType(chanID)
            try:
                chanStorage = self.item.ChannelStorageType(chanID)
            except:
                chanStorage = None

            if chanName not in bypassList:
                # [index, symbol, name ]
                if chanName in self.meta.OutputList:
                    self.uCahnOutAppend(
                        [self._eval.AddChannelName(self.item, chanName, lx.symbol.fECHAN_WRITE),
                         chanSymbol, chanName, chanStorage, chanType, True])
                    # Add to channel list
                    self.meta.ChannelList.append([chanName, 'Out'])
                else:
                    self.uCahnInAppend(
                        [self._eval.AddChannelName(self.item, chanName, lx.symbol.fECHAN_READ),
                         chanSymbol, chanName, chanStorage, chanType, False])
                    # Add to channel list
                    self.meta.ChannelList.append([chanName, 'In'])

            self.meta.PopList = self.meta.ChannelList[:]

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

    def mod_Test(self, item, index):
        # Check to see if any channels have been added/removed
        lxObject = lx.object.Item(item)
        stayedTheSame = True

        if self.meshGraphs.RevCount(item) != self.meshCount:
            stayedTheSame = False

        return False

    def mod_Evaluate(self):
        # Evaluate Graphs
        self.mod_EvalGraphs()
        self.logSystem.out('Evaluating')
        execPython = ''

        # Set Local Variables
        setOutput = self.setOutput
        # pyFloatOut = self._output_index
        meshList = self.meshList
        tagOutputs = self.TagOutputs
        tagInputs = self.TagInputs
        ExpChannels = self.meta
        userChannels = self.channelDict
        userVectorChannels = self.userVectorChannels
        out = self.logSystem.out
        MOD_Item = self.MOD_Item
        remap = self.remap

        # Get the python code
        if not MOD_Item.hasTag('DESC'):  # Tag: CODE
            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag(MOD_Item)
            tag.Set(tagID, '')
        else:
            execPython = MOD_Item.readTag('DESC')

        # Get Value
        isEnabled = self._attr.GetInt(self._enableOp_index)

        # Set Value
        if isEnabled:
            # if any code exists
            if len(execPython) > 0:
                try:
                    # Attempt to execute the code
                    exec execPython  # in myDict
                    # Reset Error line
                    try:
                        self.setLine(self.MOD_Item.name, 0)
                    except:
                        self.logSystem.out("setLine Error")
                except:

                    try:
                        ErrLine = False
                        tracebackLine = ''
                        tracebackInt = 0
                        tracebackText = traceback.format_exc()
                        tracebackMsg = []

                        # Find the line the error was on
                        for line in tracebackText.split('\n'):
                            if not ErrLine:
                                if 'File "<string>", line' in line:
                                    tracebackLine = line.split(', ')[1]
                                    tracebackInt = int(tracebackLine.split(' ')[1])
                                    ErrLine = True
                            else:
                                tracebackMsg.append(line)

                        self.logSystem.out(
                            'Error in ' + tracebackLine + ' on "' + self.MOD_Item.name + '"',
                            MSG_ERROR)
                        self.logSystem.out('\n'.join(tracebackMsg), MSG_ERROR)

                        # prep Error tag
                        self.setLine(self.MOD_Item.name, tracebackInt)
                    except:
                        pass

    def setLine(self, itemName, line):
        tops = PySide.QtGui.QApplication.topLevelWidgets()
        for top in tops:
            if top.windowTitle() == "PyExpress Editor: " + itemName:
                child = top.children()[2]
                childCnt = len(child.children())
                if childCnt > 1:
                    editor = child.children()[1]
                elif childCnt == 1:
                    editor = child.children()[0]
                if childCnt >= 1:
                    editor._errorLine = int(line)
                    editor.highlightErrorLine()

    def TagOutputs(self, *args):
        pass

    def TagInputs(self, *args):
        pass

    def remap(self, value, to_min, to_max, from_min, from_max, clamp=False, invert=False):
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

    def setOutput(self, output, value):

        # Check if channel exists in the dictionary
        if output in self.outputDict:

            chan_idx, valueType = self.outputDict[output]

            if valueType in self.floatList:
                if type(value) in [type(1), type(1.0), type(1L)]:
                    self._attr.SetFlt(chan_idx, value)

            if valueType in self.intList:
                if type(value) in [type(1), type(1.0)]:
                    self._attr.SetInt(chan_idx, value)

            if valueType in self.strList:
                self._attr.setString(chan_idx, str(value))

    # self._attr.SetFlt(output, value)

    def DisableAfterExecute(self):
        pass

    def mod_EvalGraphs(self):

        # List objects for Mesh inputs
        self.meshList = []
        meshListAppend = self.meshList.append

        # Schematic mesh inputs
        for meshGraphIndex in self.meshIndexList:
            # get mesh objject
            mesh_filter = lx.object.MeshFilter(self._attr.Value(meshGraphIndex, 0))
            # cast into mesh and add to list
            meshListAppend(lx.object.Mesh(mesh_filter.Generate()))

        for channel in self.uChanInList:
            # List: [index, symbol, name, storage, type ]
            if channel[1] in self.floatList:
                self.channelDict[channel[2]] = self._attr.GetFlt(channel[0])
            elif channel[1] in self.intList:
                self.channelDict[channel[2]] = self._attr.GetInt(channel[0])
            elif channel[1] in self.strList:
                self.channelDict[channel[2]] = self._attr.GetString(channel[0])
            elif channel[1] == 'matrix4':
                self.channelDict[channel[2]] = lx.object.Matrix(self._attr.Value(channel[0], 0))
            elif channel[1] == 'quaternion':
                self.channelDict[channel[2]] = lx.object.Quaternion(self._attr.Value(channel[0], 0))

        for outChan in self.uChanOutList:
            # outputDict[Name] = Channel index, Channel Type
            self.outputDict[outChan[2]] = [outChan[0], outChan[3]]


class pyChanServer(lxifc.EvalModifier):
    # This provides methods for creating modifier instances which operate on specific channels.
    def __init__(self, meta):
        self.meta = meta
        # Get the scene service
        scn_svc = lx.service.Scene()
        # Get the item type of the modifier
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

        # Get the order of items to maintain which items the channels belong to
        self.index += 1

        # Set the meta item
        #self.meta.current_item = item.Ident()
        #print "Eval_Next"
        print "order", lx.object.Item(item).Ident()
        return item, 0

    def eval_Alloc(self, item, index, eval):
        # The eval object allows the instance to create references to the channels it wants to be
        # able to read and write, and to cache the attributes interface needed to read their
        # values during evaluation.
        #self.meta.current_item = lx.object.Item(item).Ident()
        #print "allocate"
        return pyChanModModifier(item, eval, self.meta)


metaItem = metaObject()

# Bless Schematic inputs
tags = {lx.symbol.sSRV_USERNAME: SCHEM_MESH_NAME}
lx.bless(SchematicMeshInputs, SCHEM_MESH_GRAPH, tags)

# Add all schematic graphs to a list
graphList = [SCHEM_MESH_GRAPH]

tags = {lx.symbol.sMOD_TYPELIST: SERVER_NAME, lx.symbol.sMOD_GRAPHLIST: ' '.join(graphList),
        lx.symbol.sSRV_LOGSUBSYSTEM: LOG_NAME}
lx.bless(pyChanServer, SERVER_NAME, tags, metaItem)

# sITYPE_ITEMMODIFY sITYPE_CHANMODIFY
tags = {lx.symbol.sPKG_SUPERTYPE: lx.symbol.sITYPE_ITEMMODIFY,
        lx.symbol.sPKG_GRAPHS: ';'.join(graphList)}
lx.bless(pyChanModPackage, SERVER_NAME, tags, metaItem)
