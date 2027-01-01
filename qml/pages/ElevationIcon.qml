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

// Mountain profile showing elevations, in the style of https://avalanche.report
//  - danger levels: set "low" and "high"
//  - affected elevations: set "range" to all, above, below or middle
Item {
    id: root

    property string range: ""
    property int low: 0
    property int high: 0
    // labels of the limits
    property string lowerText: ""
    property string upperText: ""
    property color lineColor: Theme.primaryColor
    property real iconHeight: Theme.iconSizeLarge
    property real fontSize: Theme.fontSizeSmall

    readonly property bool split: range === "" && low !== high
    readonly property bool hasLower: range === "above" || range === "middle"
    readonly property bool hasUpper: range === "below" || range === "middle"

    // The profile is drawn in a coordinate system with a height of 72
    readonly property real unit: iconHeight / 72
    readonly property real lowerY: 48
    readonly property real upperY: 25
    readonly property real splitY: 42
    readonly property real profileWidth: 100
    readonly property real drawingWidth: ((split && lowerText !== "") || hasLower || hasUpper) ? 116 : profileWidth

    implicitWidth: canvas.width + Math.max(lowerLabel.visible ? lowerLabel.width + Theme.paddingSmall : 0,
                                           upperLabel.visible ? upperLabel.width + Theme.paddingSmall : 0)
    implicitHeight: iconHeight
    width: implicitWidth
    height: implicitHeight

    onRangeChanged: canvas.requestPaint()
    onLowChanged: canvas.requestPaint()
    onHighChanged: canvas.requestPaint()
    onLineColorChanged: canvas.requestPaint()

    Canvas {
        id: canvas

        width: Math.ceil(root.drawingWidth * root.unit)
        height: Math.ceil(root.iconHeight)
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        function profile(ctx) {
            ctx.beginPath()
            ctx.moveTo(3, 69)
            ctx.lineTo(38, 12)
            ctx.lineTo(45, 21)
            ctx.lineTo(57, 3)
            ctx.lineTo(97, 69)
            ctx.closePath()
        }

        function fillBand(ctx, top, bottom, color) {
            ctx.fillStyle = color
            ctx.fillRect(0, top, root.profileWidth, bottom - top)
        }

        // official colours of the EAWS
        function fillLevel(ctx, top, bottom, level) {
            if (level < 1) {
                return
            }
            fillBand(ctx, top, bottom, ["#ccff66", "#ffff00", "#ff9900", "#ff0000", "#ff0000"][level - 1])
            if (level === 5) {
                var size = 8
                ctx.fillStyle = "#000000"
                for (var row = 0; top + row * size < bottom; row++) {
                    for (var x = (row % 2) * size; x < root.profileWidth; x += 2 * size) {
                        ctx.fillRect(x, top + row * size, size, Math.min(size, bottom - top - row * size))
                    }
                }
            }
        }

        // without label the line ends at the right slope of the mountain
        function line(ctx, left, y) {
            var slope = 57 + (y - 3) * 40 / 66
            ctx.beginPath()
            ctx.moveTo(left, y)
            ctx.lineTo(root.drawingWidth > root.profileWidth ? root.drawingWidth - 1 : slope, y)
            ctx.stroke()
        }

        // direction: -1 up, 1 down
        function arrow(ctx, y, direction) {
            ctx.beginPath()
            ctx.moveTo(101, y + direction * 5)
            ctx.lineTo(107, y + direction * 11)
            ctx.lineTo(113, y + direction * 5)
            ctx.stroke()
        }

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.scale(root.unit, root.unit)

            ctx.save()
            profile(ctx)
            ctx.clip()
            if (root.range !== "") {
                fillBand(ctx, root.hasUpper ? root.upperY : 0, root.hasLower ? root.lowerY : 72, "#19abff")
            } else if (root.split) {
                fillLevel(ctx, 0, root.splitY, root.high)
                fillLevel(ctx, root.splitY, 72, root.low)
            } else {
                fillLevel(ctx, 0, 72, root.high)
            }
            ctx.restore()

            ctx.strokeStyle = root.lineColor
            ctx.lineWidth = 2
            ctx.lineJoin = "round"
            ctx.lineCap = "round"
            if (root.split) {
                line(ctx, 19.6, root.splitY)
            }
            if (root.hasLower) {
                line(ctx, 15.9, root.lowerY)
                if (root.range !== "middle") {
                    arrow(ctx, root.lowerY, -1)
                }
            }
            if (root.hasUpper) {
                line(ctx, 30, root.upperY)
                if (root.range !== "middle") {
                    arrow(ctx, root.upperY, 1)
                }
            }
            profile(ctx)
            ctx.stroke()
        }
    }

    // Danger levels inside of the profile
    Repeater {
        model: root.range !== "" ? [] : root.split ? [[root.high, 29.5], [root.low, 55.5]] : [[root.high, 46]]

        Label {
            visible: modelData[0] > 0
            x: 53 * root.unit - width / 2
            y: modelData[1] * root.unit - height / 2
            text: modelData[0]
            color: modelData[0] > 3 ? "white" : "#222222"
            style: modelData[0] === 5 ? Text.Outline : Text.Normal
            styleColor: "black"
            font.pixelSize: 19 * root.unit
            font.bold: true
        }
    }

    Label {
        id: upperLabel
        visible: text !== ""
        x: canvas.width + Theme.paddingSmall
        y: root.upperY * root.unit - height / 2
        text: root.hasUpper ? root.upperText : ""
        color: root.lineColor
        font.pixelSize: root.fontSize
    }

    Label {
        id: lowerLabel
        visible: text !== ""
        x: canvas.width + Theme.paddingSmall
        y: (root.split ? root.splitY : root.lowerY) * root.unit - height / 2
        text: (root.split || root.hasLower) ? root.lowerText : ""
        color: root.lineColor
        font.pixelSize: root.fontSize
    }
}
