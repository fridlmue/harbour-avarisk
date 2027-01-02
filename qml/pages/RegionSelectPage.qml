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
import org.freedesktop.contextkit 1.0
import io.thp.pyotherside 1.5

Page {
    property string providerID
    property var regionPrefixes: []
    property string country
    property string macroRegion 
    property string connection

    ContextProperty {
       key: "Internet.NetworkState"

       onValueChanged: {
           connection = value
       }
    }

    SilicaListView {
        id:regionSelectionView

        VerticalScrollDecorator {}

        model: ListModel { id: regionModel }

        anchors.fill: parent
        header: PageHeader {
            description: qsTr("Select Region")
            title: country + " - " + macroRegion
        }
        delegate: BackgroundItem {
            id: firstListViewDelegate

            onClicked: pageStack.push(Qt.resolvedUrl("BulletinView.qml"), {"regionID": model.regionID, "regionName": model.name, "country": country, "macroRegion": macroRegion, "connection": connection})

            Label {
                x: Theme.horizontalPageMargin
                text: model.name
                anchors.verticalCenter: parent.verticalCenter
                color: firstListViewDelegate.highlighted ? Theme.highlightColor : Theme.primaryColor
            }

        }

    }

    Python {
        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl('.'))
            importModule('regions', function () {})
            call('regions.get_regions', [providerID, regionPrefixes, Qt.locale().name], function(regions) {
                for (var i = 0; i < regions.length; i++) {
                    regionModel.append(regions[i])
                }
            })
        }

        onError: console.log('python error: ' + traceback)
    }

    Image {
        id: bgImg
        asynchronous: true
        fillMode: Image.PreserveAspectFit
        opacity: 0.20
        source: "qrc:///res/bg_" + ( Theme.colorScheme ? "light" : "dark" ) + "_page.svg"
        anchors {
            left: parent.left
            bottom: parent.bottom
        }
    }

}
