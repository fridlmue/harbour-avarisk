/*
    Copyright (C) 2020 Friedrich Mütschele and other contributors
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

// Compass rose showing the affected aspects, in the style of https://avalanche.report
Item {
    id: root

    // CAAMLv6 aspects: N, NE, E, SE, S, SW, W, NW
    property var aspects: []
    property color lineColor: Theme.primaryColor

    // The rose is drawn in a coordinate system with a size of 72, like ElevationIcon
    readonly property real unit: height / 72

    implicitWidth: Theme.iconSizeLarge
    implicitHeight: Theme.iconSizeLarge
    width: implicitWidth
    height: implicitHeight

    onAspectsChanged: canvas.requestPaint()
    onLineColorChanged: canvas.requestPaint()

    Canvas {
        id: canvas

        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        function segment(ctx, index) {
            var angle = index * Math.PI / 4
            var half = Math.PI / 8
            ctx.beginPath()
            ctx.moveTo(36, 36)
            ctx.lineTo(36 + 26.5 * Math.sin(angle - half), 36 - 26.5 * Math.cos(angle - half))
            ctx.lineTo(36 + 34.5 * Math.sin(angle), 36 - 34.5 * Math.cos(angle))
            ctx.lineTo(36 + 26.5 * Math.sin(angle + half), 36 - 26.5 * Math.cos(angle + half))
            ctx.closePath()
        }

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.scale(root.unit, root.unit)

            var directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
            var i
            ctx.fillStyle = "#19abff"
            for (i = 0; i < directions.length; i++) {
                if (root.aspects.indexOf(directions[i]) !== -1) {
                    segment(ctx, i)
                    ctx.fill()
                }
            }

            ctx.strokeStyle = root.lineColor
            ctx.lineWidth = 2
            ctx.lineJoin = "round"
            for (i = 0; i < directions.length; i++) {
                segment(ctx, i)
                ctx.stroke()
            }
        }
    }

    Repeater {
        model: [["N", 15], ["S", 57]]

        Label {
            x: (root.width - width) / 2
            y: modelData[1] * root.unit - height / 2
            text: modelData[0]
            color: root.lineColor
            font.pixelSize: 13 * root.unit
            font.bold: true
        }
    }
}
