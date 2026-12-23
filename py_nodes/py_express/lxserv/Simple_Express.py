import lx, lxu
import lxifc
from pyexpress import utils

SERVER_NAME = "SimpleExpress"
"""
scene = lxu.select.SceneSelection().current()
scene.EvalModInvalidate("SimpleExpress")
"""
CHAN_WRITE = lx.symbol.fECHAN_WRITE
CHAN_READ = lx.symbol.fECHAN_READ


class metaObject(object):

    def __init__(self):
        self.inputs = []
        self.outputs = ["TestOutput"]

    def update_inputs(self, inputs):
        for channel in inputs:
            if channel not in self.inputs and channel != "":
                self.inputs.append(channel.strip())

    def update_outputs(self, outputs):
        for channel in outputs:
            if channel not in self.outputs and channel != "":
                self.outputs.append(channel.strip())


class pySimpleInstance(lxifc.PackageInstance):
    pass


class pySimplePackage(lxifc.Package, lxifc.ChannelUI):

    def __init__(self, meta):
        """

        Args:
            meta (metaObject):
        """
        self.srvGUID = lx.service.GUID()
        self.meta = meta
        self.item = None

    def pkg_SetupChannels(self, add_chan):

        self.add_chan = lxu.object.AddChannel(add_chan)

        self.add_chan.NewChannel("Exec", lx.symbol.sTYPE_BOOLEAN)
        self.add_chan.SetDefault(0.0, 0)

        self.add_chan.NewChannel("TestOutput", lx.symbol.sTYPE_FLOAT)
        self.add_chan.SetDefault(0.0, 0)

    def pkg_TestInterface(self, guid):
        return self.srvGUID.Compare(guid, lx.symbol.u_PACKAGEINSTANCE) == 0

    def pkg_Attach(self):
        return pySimpleInstance()

    def cui_UIHints(self, name, chan_hint):

        hints = lx.object.UIHints(chan_hint)

        # TODO: What item is this channel from?
        print("UIHint", name)
        if name in self.meta.inputs:
            hints.ChannelFlags(lx.symbol.fUIHINTCHAN_INPUT_ONLY | lx.symbol.fUIHINTCHAN_SUGGESTED)

        if name in self.meta.outputs:
            hints.ChannelFlags(lx.symbol.fUIHINTCHAN_OUTPUT_ONLY | lx.symbol.fUIHINTCHAN_SUGGESTED)


class pyChanModModifier(lxifc.Modifier):

    def __init__(self, item, eval, meta):
        # Initialize Dynamic Attributes into the modifier
        self.meta = meta

        self.attr = lx.object.Attributes(eval)
        self.eval = lx.object.Evaluation(eval)
        self.item = lxu.object.Item(item)
        self.add_chan = self.eval.AddChannelName
        self.channels = {}
        self.inputs = {}
        self.outputs = {}
        self.bypassList = ['meshOpObj', 'enable', 'selectionType', 'pythonCode', 'pythonExecute',
                           'useWorldXfrm', "Exec", 'draw', "TestOutput"]
        print("Init")
        utils.check_tags(self.item)
        utils.update_meta(self.meta, self.item)
        self.prep_channels()

        # Plugin values
        self.enable_index = self.add_chan(self.item, "Exec", CHAN_READ)
        self.test_index = self.add_chan(self.item, "TestOutput", CHAN_WRITE)

    def mod_Test(self, item, index):
        return False

    def mod_Evaluate(self):
        print("Evaluating")
        # Get the input user channels:
        self.get_channels()

        # TODO: Do the thing here

        # Set outputs.
        if self.attr.GetInt(self.enable_index):
            self.attr.SetFlt(self.test_index, 5.0)
        else:
            self.attr.SetFlt(self.test_index, 10.0)

    def prep_channels(self):
        # User values
        for input_chan in self.meta.inputs:
            if input_chan not in self.bypassList and input_chan not in self.inputs:
                eval_index = self.add_chan(self.item, input_chan, CHAN_READ)
                input_type = self.attr.TypeName(eval_index)
                self.inputs[input_chan] = {"index": eval_index, "type": input_type}
        for output_chan in self.meta.outputs:
            if output_chan not in self.bypassList and output_chan not in self.outputs:
                eval_index = self.add_chan(self.item, output_chan, CHAN_WRITE)
                output_type = self.attr.TypeName(eval_index)
                self.outputs[output_chan] = {"index": eval_index, "type": output_type}

    def get_channels(self):

        for channel in self.inputs:
            chan_data = self.inputs.get(channel)
            chan_type = chan_data.get("type")
            chan_index = chan_data.get("index")
            if chan_type in utils.FLOAT_CHAN:
                self.channels[channel] = self.attr.GetFlt(chan_index)
            elif chan_type in utils.INT_CHAN:
                self.channels[channel] = self.attr.GetInt(chan_index)
            elif chan_type in utils.STR_CHAN:
                self.channels[channel] = self.attr.GetString(chan_index)
            elif chan_type == "matrix4":
                self.channels[channel] = lx.object.Matrix(self.attr.Value(chan_index, 0))
            elif chan_type == "quaternion":
                self.channels[channel] = lx.object.Quaternion(self.attr.Value(chan_index, 0))

        print(self.channels)


class pySimpleServer(lxifc.EvalModifier):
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
        self.scene = lxu.object.Scene(scene)
        self.index = 0
        self.count = self.scene.ItemCount(self.itemType)

    def eval_Next(self):
        # Returns the item and index for the next key channel for this modifier in the current
        # scene. If the last one has already been read, this method returns null.
        # Check if last item
        if self.index >= self.count:
            return 0, 0
        else:
            # Get the item by its index
            item = self.scene.ItemByIndex(self.itemType, self.index)
            print("NEXT", item.Ident())
            # increment the index for the next iteration
            self.index += 1
            return item, 0

    def eval_Alloc(self, item, index, eval):
        return pyChanModModifier(item, eval, self.meta)


lx.metaItem = metaObject()
tags = {lx.symbol.sMOD_TYPELIST: SERVER_NAME}
lx.bless(pySimpleServer, SERVER_NAME, tags, lx.metaItem)

tags = {lx.symbol.sPKG_SUPERTYPE: lx.symbol.sITYPE_ITEMMODIFY}
lx.bless(pySimplePackage, SERVER_NAME, tags, lx.metaItem)
