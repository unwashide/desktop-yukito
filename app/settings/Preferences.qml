import QtCore
import Quickshell

Settings {
    location: "file://" + (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/yukino-pet/settings.ini"
    property int magnification: 2
    property int activity: 1
    property bool speech: true
    property bool gravity: true
    // Qt Settings schedules a write of all properties on the first missing
    // key. Append new options after the existing ones so they load first.
    property bool anime: false
    property string characterPrompt: ""
    property bool voice: true
}
