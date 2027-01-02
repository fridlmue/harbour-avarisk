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
import "../pages"

CoverBackground {

    id: coverPage
    transparent: true

    Column {

        anchors.topMargin: Theme.paddingLarge
        anchors.fill: parent
        spacing: Theme.paddingSmall
        anchors.rightMargin: Theme.paddingLarge
        anchors.leftMargin: Theme.paddingLarge

        Label {
            id: coverCountry
            anchors {
                horizontalCenter: parent.Center
            }
            width: parent.width
            text: coverExchange.country + "<br />" + coverExchange.region
            horizontalAlignment: Text.AlignRight
            font.pixelSize: Theme.fontSizeLarge
        }

        Label {
            id: coverMicroRegion
            anchors {
                horizontalCenter: parent.Center
            }
            wrapMode: Text.Wrap
            width: parent.width
            text: coverExchange.microRegion
            horizontalAlignment: Text.AlignRight
            font.pixelSize: (coverExchange.microRegion.length > 30) ? Theme.fontSizeSmall : Theme.fontSizeMedium
        }

        Rectangle {
            height: Theme.paddingSmall
            width: Theme.paddingLarge
            opacity: 0.0
        }

        Label {
            visible: coverExchange.expired
            width: parent.width
            text: qsTr("No longer valid")
            color: Theme.highlightColor
            font.pixelSize: Theme.fontSizeSmall
            wrapMode: Text.Wrap
        }

        // no rating
        Label {
            visible: !coverExchange.dangerMain
            width: parent.width
            text: coverExchange.levelText
            opacity: coverExchange.expired ? Theme.opacityLow : 1.0
            wrapMode: Text.Wrap
        }

        Grid {
            visible: !!coverExchange.dangerMain
            opacity: coverExchange.expired ? Theme.opacityLow : 1.0
            columns: 2
            spacing: Theme.paddingLarge
            anchors.leftMargin: Theme.paddingLarge
            Label {
                text: coverExchange.levelText + " " + coverExchange.dangerMain
                font.pixelSize: Theme.fontSizeLarge
            }
            Image {
                source: coverExchange.dangerMain ? "qrc:///res/danger-levels/level_" + coverExchange.dangerMain + ".png" : ""
                width: Theme.iconSizeMedium
                height: sourceSize.width > 0 ? width * sourceSize.height / sourceSize.width : 0
            }
            Label {
                text: coverExchange.validHeight
                font.pixelSize: Theme.fontSizeSmall
            }
            ElevationIcon {
                visible: high > 0 || low > 0
                low: coverExchange.dangerL || 0
                high: coverExchange.dangerH || 0
                iconHeight: Theme.iconSizeMedium
            }

        }
    }

    Image {
        id: bgImg
        asynchronous: true
        fillMode: Image.PreserveAspectFit
        opacity: 0.30
        source: "qrc:///res/bg_" + ( Theme.colorScheme ? "light" : "dark" ) + ".svg"
        anchors {
            centerIn: parent
        }
        sourceSize {
            width: coverPage.width
            height: coverPage.height
        }
    }
}

