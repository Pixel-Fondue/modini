class Styles(object):
    """Stylesheets for the script editor"""
    CODE_EDITOR = (
        "QPlainTextEdit{{ background-color: {}; "
        "font: {}pt; " 
        "font-family: {}, {}, monospace;"
        "color:{}}}"
    )

    PYMOP_WINDOW = (
        "QPlainTextEdit[code='modified']{"
        "    border: 1px solid rgb(253,94,65);}"
        "QPlainTextEdit[code='saved']{"
        "    border: 1px solid rgb(0,255,127);}"
        "QPlainTextEdit[code='load']{"
        "    border: 1px solid rgb(0,127,255);}"
    )
