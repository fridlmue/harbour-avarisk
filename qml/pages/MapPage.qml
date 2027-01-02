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


import QtQuick 2.6
import Sailfish.Silica 1.0
import QtPositioning 5.4
import io.thp.pyotherside 1.5

// Map with the danger levels of all regions
Page {
    id: page

    property string connection: ""
    // geographic position of the device, updated while the map is visible
    property var coordinate: null
    readonly property var position: project(coordinate)
    property bool centerWhenFound: false

    property var map: null
    property var ratings: ({})
    property date day: new Date()
    property bool hasTomorrow: false
    property bool loading: true
    property string message: ""

    signal regionSelected(string regionID)

    readonly property var levelColors: ["#9a9a9a", "#ccff66", "#ffff00", "#ff9900", "#ff0000", "#000000"]

    // Swiping moves the map, going back is possible outside of it
    backNavigation: !(tapArea.pressed || flickable.moving || pinchArea.pinch.active)

    function isoDay(date) {
        return Qt.formatDate(date, "yyyy-MM-dd")
    }

    function today() {
        return new Date()
    }

    function tomorrow() {
        var date = new Date()
        date.setDate(date.getDate() + 1)
        return date
    }

    function isToday() {
        return isoDay(day) === isoDay(today())
    }

    function loadRatings(date) {
        loading = true
        message = ""
        python.call("regionmap.get_ratings", [isoDay(date), StandardPaths.cache, isOnline()], function(result) {
            loading = false
            if (isoDay(date) === isoDay(tomorrow())) {
                if (!result) {
                    // not published yet
                    hasTomorrow = false
                    loadRatings(today())
                    return
                }
                hasTomorrow = true
            }
            day = date
            ratings = result || {}
            message = result ? "" : qsTr("No danger levels available")
            flickable.repaint()
        })
    }

    // Returns the point on the map (Web Mercator projection), or null if the position is unknown
    function project(coordinate) {
        if (!coordinate || !coordinate.isValid) {
            return null
        }
        var y = Math.log(Math.tan(Math.PI / 4 + coordinate.latitude * Math.PI / 360)) / (2 * Math.PI)
        return {"x": (coordinate.longitude + 180) / 360 * 1000000, "y": (0.5 - y) * 1000000}
    }

    function showPosition() {
        centerWhenFound = position === null
        if (position) {
            // about 120 km wide
            flickable.show(position.x, position.y, Math.max(flickable.zoom, flickable.width / 4500))
        }
    }

    function isOnline() {
        return connection === "connected" || connection === ""
    }

    // Converts the differences to coordinates and adds the bounds
    function decode(flat) {
        var x = 0
        var y = 0
        var ring = {"points": flat, "left": Infinity, "right": -Infinity, "top": Infinity, "bottom": -Infinity}
        for (var i = 0; i < flat.length; i += 2) {
            x += flat[i]
            y += flat[i + 1]
            flat[i] = x
            flat[i + 1] = y
            ring.left = Math.min(ring.left, x)
            ring.right = Math.max(ring.right, x)
            ring.top = Math.min(ring.top, y)
            ring.bottom = Math.max(ring.bottom, y)
        }
        return ring
    }

    function setMap(json) {
        var data = JSON.parse(json)
        data.countries = data.countries.map(decode)
        data.regions = data.regions.map(function(region) {
            return {"regionID": region[0], "rings": region[1].map(decode)}
        })
        map = data
        flickable.showAlps()
    }

    PositionSource {
        id: positionSource

        function update() {
            if (position.coordinate.isValid) {
                coordinate = position.coordinate
                if (centerWhenFound) {
                    showPosition()
                }
            }
        }

        updateInterval: 5000
        active: page.status === PageStatus.Active && Qt.application.active
        onPositionChanged: update()
        // last known position
        Component.onCompleted: update()
    }

    PageHeader {
        id: header
        title: qsTr("Danger Map")
        description: Qt.formatDate(day, Qt.DefaultLocaleLongDate)
    }

    Item {
        id: viewport

        clip: true
        anchors {
            top: header.bottom
            left: parent.left
            right: parent.right
            bottom: footer.top
        }

        Flickable {
            id: flickable

            // the part of the map which can be shown: most of Europe
            readonly property real mapLeft: 428000
            readonly property real mapTop: 217000
            readonly property real mapWidth: 200000
            readonly property real mapHeight: 183000
            // pixels per unit of the map
            readonly property real zoom: contentWidth / mapWidth
            readonly property real minZoom: Math.max(width / mapWidth, height / mapHeight)
            readonly property real maxZoom: Theme.pixelRatio * 0.4

            property Item front: canvas1
            property Item back: canvas2
            property bool painting: false
            property bool repaintNeeded: false

            anchors.fill: parent
            boundsBehavior: Flickable.StopAtBounds

            function show(centerX, centerY, newZoom) {
                newZoom = Math.max(minZoom, Math.min(maxZoom, newZoom))
                contentWidth = mapWidth * newZoom
                contentHeight = mapHeight * newZoom
                contentX = Math.max(0, Math.min(contentWidth - width, (centerX - mapLeft) * newZoom - width / 2))
                contentY = Math.max(0, Math.min(contentHeight - height, (centerY - mapTop) * newZoom - height / 2))
                repaint()
            }

            function showAlps() {
                show(530500, 353500, width / 31000)
            }

            // Paints the visible part in the background, and shows it when finished
            function repaint() {
                if (!map || width <= 0 || height <= 0) {
                    return
                }
                if (painting) {
                    repaintNeeded = true
                    return
                }
                painting = true
                repaintNeeded = false
                back.paintedZoom = zoom
                back.originX = mapLeft + (contentX - (back.width - width) / 2) / zoom
                back.originY = mapTop + (contentY - (back.height - height) / 2) / zoom
                back.requestPaint()
            }

            function finished(canvas) {
                if (!painting || canvas !== back) {
                    return
                }
                back = front
                front = canvas
                painting = false
                if (repaintNeeded) {
                    repaint()
                }
            }

            function repaintIfMoved() {
                var x = Math.abs(contentX - front.x - (front.width * front.scale - width) / 2)
                var y = Math.abs(contentY - front.y - (front.height * front.scale - height) / 2)
                if (x > width / 6 || y > height / 6) {
                    repaint()
                }
            }

            onContentXChanged: repaintIfMoved()
            onContentYChanged: repaintIfMoved()
            onMovementEnded: repaint()
            onWidthChanged: if (map) showAlps()

            MapCanvas { id: canvas1; mapPage: page; view: flickable }
            MapCanvas { id: canvas2; mapPage: page; view: flickable }

            Rectangle {
                visible: page.position !== null
                x: visible ? (page.position.x - flickable.mapLeft) * flickable.zoom - width / 2 : 0
                y: visible ? (page.position.y - flickable.mapTop) * flickable.zoom - height / 2 : 0
                width: Theme.iconSizeSmall
                height: width
                radius: width / 2
                color: "white"
                border.color: "black"
                border.width: Math.max(1, width / 16)

                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * 0.65
                    height: width
                    radius: width / 2
                    color: "#0a6cff"
                }
            }

            PinchArea {
                id: pinchArea

                property real startZoom

                width: flickable.contentWidth
                height: flickable.contentHeight

                onPinchStarted: startZoom = flickable.zoom
                onPinchUpdated: {
                    flickable.contentX += pinch.previousCenter.x - pinch.center.x
                    flickable.contentY += pinch.previousCenter.y - pinch.center.y
                    var newZoom = Math.max(flickable.minZoom, Math.min(flickable.maxZoom, startZoom * pinch.scale))
                    flickable.resizeContent(flickable.mapWidth * newZoom, flickable.mapHeight * newZoom, pinch.center)
                }
                onPinchFinished: {
                    flickable.returnToBounds()
                    flickable.repaint()
                }

                MouseArea {
                    id: tapArea
                    anchors.fill: parent
                    onClicked: {
                        var x = flickable.mapLeft + mouse.x / flickable.zoom
                        var y = flickable.mapTop + mouse.y / flickable.zoom
                        python.call("regionmap.find_region_at", [x, y], function(regionID) {
                            if (regionID && page.status === PageStatus.Active) {
                                regionSelected(regionID)
                            }
                        })
                    }
                }
            }
        }

        // Center the map on the own position
        Rectangle {
            anchors {
                right: parent.right
                bottom: parent.bottom
                margins: Theme.paddingLarge
            }
            width: Theme.itemSizeSmall
            height: width
            radius: width / 2
            color: Theme.rgba("black", 0.7)

            IconButton {
                anchors.fill: parent
                visible: !centerWhenFound
                icon.source: "image://theme/icon-m-gps?white"
                onClicked: showPosition()
            }

            BusyIndicator {
                anchors.centerIn: parent
                size: BusyIndicatorSize.Small
                running: centerWhenFound
            }
        }

        Label {
            visible: text !== ""
            anchors {
                horizontalCenter: parent.horizontalCenter
                top: parent.top
                topMargin: Theme.paddingLarge
            }
            text: centerWhenFound ? qsTr("Searching position…") : message
            color: Theme.highlightColor
        }

        BusyIndicator {
            size: BusyIndicatorSize.Large
            anchors.centerIn: parent
            running: loading || !map
        }
    }

    Column {
        id: footer

        anchors {
            left: parent.left
            right: parent.right
            bottom: parent.bottom
            bottomMargin: Theme.paddingMedium
        }
        spacing: Theme.paddingSmall

        // Legend
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            topPadding: Theme.paddingMedium
            spacing: Theme.paddingSmall

            Repeater {
                model: [1, 2, 3, 4, 5, 0]

                Rectangle {
                    width: Theme.itemSizeExtraSmall
                    height: Theme.fontSizeMedium * 1.4
                    color: levelColors[modelData]
                    border.width: modelData === 5 ? 3 : 0
                    border.color: "#ff0000"

                    Label {
                        anchors.centerIn: parent
                        text: modelData || "–"
                        color: modelData > 3 ? "white" : "black"
                        font.pixelSize: Theme.fontSizeSmall
                    }
                }
            }
        }

        Button {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: hasTomorrow
            text: isToday() ? qsTr("Show tomorrow") : qsTr("Show today")
            onClicked: loadRatings(isToday() ? tomorrow() : today())
        }

        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            text: qsTr("Data: %1").arg("avalanche.report, EAWS, Natural Earth")
            font.pixelSize: Theme.fontSizeExtraSmall
            color: Theme.secondaryColor
        }
    }

    Python {
        id: python

        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl('.'))
            importModule("regionmap", function() {
                python.call("regionmap.get_map", [], setMap)
                // The bulletins for the next day are mostly published in the evening
                loadRatings(today().getHours() >= 17 ? tomorrow() : today())
            })
        }

        onError: {
            console.log("python error: " + traceback)
            loading = false
        }
    }
}
