/*
    Copyright (C) 2027 Friedrich Mütschele and other contributors
    This file is part of avaRisk.
    avaRisk is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.
    avaRisk is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
    GNU General Public License for more details.
    You should have received a copy of the GNU General Public License
    along with avaRisk. If not, see <http://www.gnu.org/licenses/>.
*/


import QtQuick 2.2
import Sailfish.Silica 1.0
import io.thp.pyotherside 1.5

// Favorite regions, used by all pages
Item {
    id: root

    // region IDs in the order of the user
    property var ids: []
    // progress of downloadAll()
    property bool downloading: false
    property string downloadStatus: ""

    property bool loaded: false

    function contains(regionID) {
        return ids.indexOf(regionID) !== -1
    }

    function add(regionID) {
        if (loaded && !contains(regionID)) {
            store(ids.concat([regionID]))
        }
    }

    function remove(regionID) {
        store(ids.filter(function(id) { return id !== regionID }))
    }

    // offset: -1 up, 1 down
    function move(regionID, offset) {
        var list = ids.slice()
        var index = list.indexOf(regionID)
        var target = index + offset
        if (index === -1 || target < 0 || target >= list.length) {
            return
        }
        list.splice(index, 1)
        list.splice(target, 0, regionID)
        store(list)
    }

    function store(list) {
        ids = list
        downloadStatus = ""
        python.call("favorites.save", [StandardPaths.data, list])
    }

    // Callback gets a list of {regionID, name, valid}
    function describe(callback) {
        python.call("favorites.describe", [ids, Qt.locale().name], callback)
    }

    // Callback gets an object {regionID: {level, tomorrow}}
    function getLevels(online, callback) {
        python.call("favorites.get_levels", [ids, StandardPaths.cache, online], callback)
    }

    // Stores the bulletins of all favorites for offline use
    function downloadAll() {
        if (downloading) {
            return
        }
        downloading = true
        downloadStatus = qsTr("Downloading...")
        python.call("favorites.get_downloads", [ids, Qt.locale().name], function(regionIDs) {
            downloadNext(regionIDs || [], 0, 0)
        })
    }

    function downloadNext(regionIDs, index, failed) {
        if (index >= regionIDs.length) {
            downloading = false
            downloadStatus = failed > 0 ? qsTr("%1 of %2 downloads failed").arg(failed).arg(regionIDs.length)
                                        : qsTr("Reports are available offline")
            return
        }
        downloadStatus = qsTr("Downloading %1 of %2").arg(index + 1).arg(regionIDs.length)
        python.call("pyCore.get_bulletin", [regionIDs[index], Qt.locale().name, StandardPaths.cache, true], function(json) {
            var ok = json && JSON.parse(json).downloaded
            downloadNext(regionIDs, index + 1, ok ? failed : failed + 1)
        })
    }

    Python {
        id: python

        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl('.'))
            importModule("pyCore", function() {})
            importModule("favorites", function() {
                call("favorites.load", [StandardPaths.data], function(list) {
                    ids = list || []
                    loaded = true
                })
            })
        }

        onError: {
            console.log("python error: " + traceback)
            if (downloading) {
                downloading = false
                downloadStatus = qsTr("Report could not be requested")
            }
        }
    }
}
