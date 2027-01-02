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

// Painted section of the map, only for use in MapPage.qml
Canvas {
    id: canvas

    property var mapPage
    property Item view

    // upper left corner on the map
    property real originX: 0
    property real originY: 0
    property real paintedZoom: 1

    x: (originX - view.mapLeft) * view.zoom
    y: (originY - view.mapTop) * view.zoom
    width: Math.ceil(view.width * 1.4)
    height: Math.ceil(view.height * 1.4)
    transformOrigin: Item.TopLeft
    scale: view.zoom / paintedZoom
    opacity: view.front === canvas ? 1 : 0
    renderStrategy: Canvas.Threaded

    onPainted: view.finished(canvas)

    // Adds a ring to the path, points which are closer than a pixel are omitted
    function addRing(ctx, ring) {
        var points = ring.points
        var lastX = (points[0] - originX) * paintedZoom
        var lastY = (points[1] - originY) * paintedZoom
        ctx.moveTo(lastX, lastY)
        for (var i = 2; i < points.length; i += 2) {
            var x = (points[i] - originX) * paintedZoom
            var y = (points[i + 1] - originY) * paintedZoom
            if (Math.abs(x - lastX) + Math.abs(y - lastY) > 1.5) {
                ctx.lineTo(x, y)
                lastX = x
                lastY = y
            }
        }
        ctx.closePath()
    }

    function addRings(ctx, rings) {
        var right = originX + width / paintedZoom
        var bottom = originY + height / paintedZoom
        var any = false
        ctx.beginPath()
        for (var i = 0; i < rings.length; i++) {
            var ring = rings[i]
            if (ring.left < right && ring.right > originX && ring.top < bottom && ring.bottom > originY) {
                addRing(ctx, ring)
                any = true
            }
        }
        return any
    }

    function paintPlaces(ctx) {
        // more places when zoomed in
        var maxRank = paintedZoom < 0.02 * Theme.pixelRatio ? 2
                    : paintedZoom < 0.05 * Theme.pixelRatio ? 7 : 10
        var fontSize = Math.round(Theme.fontSizeExtraSmall)
        var used = []
        ctx.font = fontSize + "px sans-serif"
        ctx.lineJoin = "round"
        for (var i = 0; i < mapPage.map.places.length; i++) {
            var place = mapPage.map.places[i]
            var x = (place[2] - originX) * paintedZoom
            var y = (place[3] - originY) * paintedZoom
            if (place[1] > maxRank || x < 0 || x > width || y < 0 || y > height) {
                continue
            }
            var textWidth = ctx.measureText(place[0]).width
            var box = [x - 4, y - fontSize, x + textWidth + 2 * fontSize, y + fontSize]
            var free = used.every(function(other) {
                return box[2] < other[0] || box[0] > other[2] || box[3] < other[1] || box[1] > other[3]
            })
            if (!free) {
                continue
            }
            used.push(box)
            ctx.fillStyle = "white"
            ctx.strokeStyle = "rgba(0, 0, 0, 0.8)"
            ctx.lineWidth = 2
            ctx.beginPath()
            ctx.arc(x, y, fontSize / 6, 0, 2 * Math.PI)
            ctx.stroke()
            ctx.fill()
            ctx.lineWidth = fontSize / 6
            ctx.strokeText(place[0], x + fontSize / 2, y + fontSize / 3)
            ctx.fillText(place[0], x + fontSize / 2, y + fontSize / 3)
        }
    }

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        if (!mapPage.map) {
            return
        }
        ctx.fillRule = Qt.OddEvenFill
        ctx.lineJoin = "round"

        ctx.fillStyle = Theme.rgba(Theme.primaryColor, 0.15)
        ctx.strokeStyle = Theme.rgba(Theme.primaryColor, 0.5)
        ctx.lineWidth = 1
        mapPage.map.countries.forEach(function(ring) {
            if (addRings(ctx, [ring])) {
                ctx.fill()
                ctx.stroke()
            }
        })

        mapPage.map.regions.forEach(function(region) {
            if (addRings(ctx, region.rings)) {
                var level = mapPage.ratings[region.regionID] || 0
                ctx.fillStyle = mapPage.levelColors[level]
                ctx.fill()
                ctx.strokeStyle = level === 5 ? "#ff0000" : "#505050"
                ctx.lineWidth = level === 5 ? 3 : 1
                ctx.stroke()
            }
        })

        paintPlaces(ctx)
    }
}
