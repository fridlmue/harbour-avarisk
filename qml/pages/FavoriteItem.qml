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

// Favorite region with its danger level
ListItem {
    id: item

    property string name
    property string description
    property int level: 0
    property bool isFirst: false
    property bool isLast: false

    signal moved(int offset)
    signal removed()

    contentHeight: Math.max(Theme.itemSizeMedium, labels.height + 2 * Theme.paddingSmall)

    menu: Component {
        ContextMenu {
            MenuItem {
                visible: !item.isFirst
                text: qsTr("Move up")
                onDelayedClick: item.moved(-1)
            }
            MenuItem {
                visible: !item.isLast
                text: qsTr("Move down")
                onDelayedClick: item.moved(1)
            }
            MenuItem {
                text: qsTr("Remove from favorites")
                onDelayedClick: item.removed()
            }
        }
    }

    Item {
        id: icon
        x: Theme.horizontalPageMargin
        anchors.verticalCenter: parent.verticalCenter
        width: Theme.iconSizeMedium * 1.2
        height: Theme.iconSizeMedium

        Image {
            anchors.fill: parent
            visible: item.level > 0
            source: visible ? "qrc:///res/danger-levels/level_" + item.level + ".png" : ""
            fillMode: Image.PreserveAspectFit
        }
        Label {
            anchors.centerIn: parent
            visible: item.level === 0
            text: "–"
            color: Theme.secondaryColor
        }
    }

    Column {
        id: labels
        anchors {
            left: icon.right
            leftMargin: Theme.paddingMedium
            right: parent.right
            rightMargin: Theme.horizontalPageMargin
            verticalCenter: parent.verticalCenter
        }

        Label {
            width: parent.width
            text: item.name
            truncationMode: TruncationMode.Fade
            color: item.highlighted ? Theme.highlightColor : Theme.primaryColor
        }
        Label {
            width: parent.width
            text: item.description
            wrapMode: Text.Wrap
            font.pixelSize: Theme.fontSizeExtraSmall
            color: item.highlighted ? Theme.secondaryHighlightColor : Theme.secondaryColor
        }
    }
}
