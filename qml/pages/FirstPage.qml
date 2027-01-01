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
import QtPositioning 5.4
import org.freedesktop.contextkit 1.0
import io.thp.pyotherside 1.5

Page {

    property string determined_region_name: 'n/a';
    property string determined_region_id: 'n/a';

    property string connection

    // providerID: file in eaws-regions/micro-regions_properties, prefixes: limits the region IDs
    readonly property var countries: [
        {"name": qsTr("Andorra"), "regions": [
            {"name": qsTr("Andorra"), "providerID": "AD"}
        ]},
        {"name": qsTr("Austria"), "regions": [
            {"name": qsTr("Carinthia"), "providerID": "AT-02"},
            {"name": qsTr("Niederösterreich"), "providerID": "AT-03"},
            {"name": qsTr("Oberösterreich"), "providerID": "AT-04"},
            {"name": qsTr("Salzburg"), "providerID": "AT-05"},
            {"name": qsTr("Styria"), "providerID": "AT-06"},
            {"name": qsTr("Tyrol"), "providerID": "AT-07"},
            {"name": qsTr("Vorarlberg"), "providerID": "AT-08"}
        ]},
        {"name": qsTr("Czech Republic"), "regions": [
            {"name": qsTr("Czech Republic"), "providerID": "CZ"}
        ]},
        {"name": qsTr("Finland"), "regions": [
            {"name": qsTr("Finland"), "providerID": "FI"}
        ]},
        {"name": qsTr("France"), "regions": [
            {"name": qsTr("Alpes du Nord"), "providerID": "FR", "prefixes": ["FR-01", "FR-02", "FR-03", "FR-04", "FR-05", "FR-06", "FR-07", "FR-08", "FR-09", "FR-10", "FR-11", "FR-12", "FR-14", "FR-15"]},
            {"name": qsTr("Alpes du Sud"), "providerID": "FR", "prefixes": ["FR-13", "FR-16", "FR-17", "FR-18", "FR-19", "FR-20", "FR-21", "FR-22", "FR-23"]},
            {"name": qsTr("Pyrenees"), "providerID": "FR", "prefixes": ["FR-6", "FR-7"]},
            {"name": qsTr("Corse"), "providerID": "FR", "prefixes": ["FR-4"]}
        ]},
        {"name": qsTr("Germany"), "regions": [
            {"name": qsTr("Bavaria"), "providerID": "DE-BY"}
        ]},
        {"name": qsTr("Iceland"), "regions": [
            {"name": qsTr("Iceland"), "providerID": "IS"}
        ]},
        {"name": qsTr("Italy"), "regions": [
            {"name": qsTr("Aosta Valley"), "providerID": "IT-23"},
            {"name": qsTr("Friuli Venezia Giulia"), "providerID": "IT-36"},
            {"name": qsTr("Livigno"), "providerID": "IT-25-SO-LI"},
            {"name": qsTr("Lombardy"), "providerID": "IT-25"},
            {"name": qsTr("Marche"), "providerID": "IT-57"},
            {"name": qsTr("Piedmont"), "providerID": "IT-21"},
            {"name": qsTr("South Tyrol"), "providerID": "IT-32-BZ"},
            {"name": qsTr("Trentino"), "providerID": "IT-32-TN"},
            {"name": qsTr("Veneto"), "providerID": "IT-34"},
            {"name": qsTr("Meteomont Carabinieri"), "providerID": "IT-MeteoMont"}
        ]},
        {"name": qsTr("Liechtenstein"), "regions": [
            {"name": qsTr("Liechtenstein"), "providerID": "CH", "prefixes": ["CH-33"]}
        ]},
        {"name": qsTr("Norway"), "regions": [
            {"name": qsTr("Norway"), "providerID": "NO"}
        ]},
        {"name": qsTr("Poland"), "regions": [
            {"name": qsTr("Polish Tatras"), "providerID": "PL-12"},
            {"name": qsTr("Other regions"), "providerID": "PL"}
        ]},
        {"name": qsTr("Romania"), "regions": [
            {"name": qsTr("Romania"), "providerID": "RO"}
        ]},
        {"name": qsTr("Slovakia"), "regions": [
            {"name": qsTr("Slovakia"), "providerID": "SK"}
        ]},
        {"name": qsTr("Slovenia"), "regions": [
            {"name": qsTr("Slovenia"), "providerID": "SI"}
        ]},
        {"name": qsTr("Spain"), "regions": [
            {"name": qsTr("Aragon"), "providerID": "ES-AR"},
            {"name": qsTr("Catalonia"), "providerID": "ES-CT"},
            {"name": qsTr("Val d'Aran"), "providerID": "ES-CT-L"},
            {"name": qsTr("Other regions"), "providerID": "ES"}
        ]},
        {"name": qsTr("Sweden"), "regions": [
            {"name": qsTr("Sweden"), "providerID": "SE"}
        ]},
        {"name": qsTr("Switzerland"), "regions": [
            {"name": qsTr("Bernese and Fribourg Alps"), "providerID": "CH", "prefixes": ["CH-112", "CH-12"]},
            {"name": qsTr("central part of the Northern flank of the Alps"), "providerID": "CH", "prefixes": ["CH-2"]},
            {"name": qsTr("Eastern part of the Northern flank"), "providerID": "CH", "prefixes": ["CH-31", "CH-32"]},
            {"name": qsTr("lower Valais and Vaud Alps"), "providerID": "CH", "prefixes": ["CH-111", "CH-13", "CH-41"]},
            {"name": qsTr("Upper Valais"), "providerID": "CH", "prefixes": ["CH-42"]},
            {"name": qsTr("northern and central Grisons"), "providerID": "CH", "prefixes": ["CH-5"]},
            {"name": qsTr("Ticino and Moesano"), "providerID": "CH", "prefixes": ["CH-6"]},
            {"name": qsTr("Engadine and southern valleys"), "providerID": "CH", "prefixes": ["CH-7"]},
            {"name": qsTr("Jura"), "providerID": "CH", "prefixes": ["CH-8"]},
            {"name": qsTr("Mittelland"), "providerID": "CH", "prefixes": ["CH-9"]}
        ]},
        {"name": qsTr("Ukraine"), "regions": [
            {"name": qsTr("Ukraine"), "providerID": "UA"}
        ]},
        {"name": qsTr("United Kingdom"), "regions": [
            {"name": qsTr("Scotland"), "providerID": "GB"}
        ]}
    ].sort(function(a, b) { return a.name.localeCompare(b.name) })

    // favorites: {regionID, name, valid}, levels: {regionID: {level, tomorrow}}
    property var favoriteRegions: []
    property var favoriteLevels: ({})

    function updateFavorites() {
        favorites.describe(function(list) {
            favoriteRegions = list || []
        })
        updateLevels()
    }

    function updateLevels() {
        if (favorites.ids.length > 0) {
            favorites.getLevels(connection === "connected" || connection === "", function(levels) {
                favoriteLevels = levels || {}
            })
        }
    }

    function favoriteDescription(region) {
        if (!region.valid) {
            return qsTr("This region was changed by EAWS, please select it again")
        }
        var group = findGroup(region.regionID)
        var parts = [group.country]
        if (group.macroRegion !== group.country) {
            parts.push(group.macroRegion)
        }
        if (favoriteLevels[region.regionID] && favoriteLevels[region.regionID].tomorrow) {
            parts.push(qsTr("danger level for tomorrow"))
        }
        return parts.join(" · ")
    }

    onStatusChanged: if (status === PageStatus.Activating) updateLevels()
    Component.onCompleted: updateFavorites()

    Connections {
        target: favorites
        onIdsChanged: updateFavorites()
    }

    Connections {
        target: Qt.application
        onActiveChanged: if (Qt.application.active) updateLevels()
    }

    ContextProperty {
       key: "Internet.NetworkState"
       onValueChanged: {
           connection = value
           updateLevels()
       }
    }

    SilicaFlickable {

        anchors.fill: parent
        contentHeight: column.height
        bottomMargin: Theme.paddingSmall

        VerticalScrollDecorator {}

        PositionSource {
           id: possrc
           updateInterval: 10000
           active: true
           onPositionChanged: {
               var coordinate = possrc.position.coordinate
               if (!coordinate.isValid) {
                   return
               }
               possrc.stop()
               // the position does not leave the device
               python.call('regionmap.find_region', [coordinate.longitude, coordinate.latitude], getRegionNameFromId)
           }
        }


        PullDownMenu {
            MenuItem {
                text: qsTr("About")
                onClicked: pageStack.push(Qt.resolvedUrl("AboutPage.qml"))
            }
            MenuItem {
                text: qsTr("Update Position")
                onClicked: {possrc.update()}
            }
            MenuItem {
                text: qsTr("Know-How")
                onClicked: pageStack.push(Qt.resolvedUrl("Education.qml"))
            }
            MenuItem {
                visible: favorites.ids.length > 0
                enabled: !favorites.downloading
                text: qsTr("Download favorites")
                onClicked: favorites.downloadAll()
            }
            MenuItem {
                text: qsTr("Danger Map")
                onClicked: {
                    var mapPage = pageStack.push(Qt.resolvedUrl("MapPage.qml"), {
                        "connection": connection,
                        "coordinate": possrc.position.coordinate
                    })
                    mapPage.regionSelected.connect(openBulletin)
                }
            }
        }

        Column {
            spacing: Theme.paddingSmall
            id: column
            width: parent.width

            PageHeader {
                title: qsTr("Show Bulletin for")
            }

            SectionHeader {
                visible: favoriteRegions.length > 0
                text: qsTr("Favorites")
            }

            Repeater {
                model: favoriteRegions

                FavoriteItem {
                    name: modelData.name
                    description: favoriteDescription(modelData)
                    level: favoriteLevels[modelData.regionID] ? favoriteLevels[modelData.regionID].level : 0
                    isFirst: index === 0
                    isLast: index === favoriteRegions.length - 1
                    onClicked: openBulletin(modelData.regionID)
                    onMoved: favorites.move(modelData.regionID, offset)
                    onRemoved: favorites.remove(modelData.regionID)
                }
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: favoriteRegions.length > 0 && text !== ""
                text: favorites.downloadStatus
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }

            SectionHeader {
                visible: favoriteRegions.length > 0
                text: qsTr("All regions")
            }

            ExpandingSectionGroup {

                Repeater {
                    model: countries

                    ExpandingSection {
                        id: section
                        readonly property var country: modelData

                        width: parent.width
                        title: country.name

                        content.sourceComponent: Column {
                            width: section.width

                            Repeater {
                                model: section.country.regions

                                BackgroundItem {
                                    id: regionItem
                                    onClicked: pageStack.push(Qt.resolvedUrl("RegionSelectPage.qml"), {
                                        "providerID": modelData.providerID,
                                        "regionPrefixes": modelData.prefixes || [],
                                        "country": section.country.name,
                                        "macroRegion": modelData.name
                                    })

                                    Label {
                                        x: Theme.horizontalPageMargin
                                        width: parent.width - 2 * x
                                        text: modelData.name
                                        truncationMode: TruncationMode.Fade
                                        anchors.verticalCenter: parent.verticalCenter
                                        color: regionItem.highlighted ? Theme.highlightColor : Theme.primaryColor
                                    }
                                }
                            }
                        }
                    }
                }
            }

            SectionHeader {
                text: qsTr("Region by GPS-Position")
            }

            Row {
                width: parent.width
                spacing: Theme.paddingMedium

                anchors {
                            left: parent.left
                            right: parent.right
                            margins: Theme.paddingLarge
                        }

                Label {
                    //anchors.verticalCenter: parent.verticalCenter
                    id: determinedRegionName
                    width: parent.width * 2 / 3
                    text: determined_region_name;
                    font.pixelSize: Theme.fontSizeLarge
                    wrapMode: Text.Wrap
                }

                Button {
                    id: requestDetermined
                    text: qsTr("Bulletin")
                    enabled: false
                    width: parent.width * 1 / 3
                    // height: 3 * width * sourceSize.height / sourceSize.width
                    onPressed: {
                        openBulletin(determined_region_id)
                    }
                }


            }

            /*
            Label {
                id:positiontext
                //anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                text: "n/a"
                font.pixelSize: Theme.fontSizeLarge
                wrapMode: Text.Wrap
            }
            */

        }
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

    // Returns names of the country and the group of a region in the list above
    function findGroup(regionID) {
        var found = {"country": "", "macroRegion": "", "length": 0}
        countries.forEach(function(country) {
            country.regions.forEach(function(group) {
                (group.prefixes || [group.providerID]).forEach(function(prefix) {
                    if (regionID.indexOf(prefix) === 0 && prefix.length > found.length) {
                        found = {"country": country.name, "macroRegion": group.name, "length": prefix.length}
                    }
                })
            })
        })
        return found
    }

    function openBulletin(regionID) {
        var group = findGroup(regionID)
        python.call('regions.get_name', [regionID, Qt.locale().name], function(name) {
            if (pageStack.busy) {
                return
            }
            pageStack.push(Qt.resolvedUrl("BulletinView.qml"), {
                "regionID": regionID,
                "regionName": name || regionID,
                "country": group.country,
                "macroRegion": group.macroRegion,
                "connection": connection
            })
        })
    }

    function getRegionNameFromId(RegionID) {
        python.call('regions.get_name', [String(RegionID), Qt.locale().name], function(name) {
            if (name) {
                determined_region_id = RegionID
                determined_region_name = name
                requestDetermined.enabled = true
            } else {
                determined_region_name = qsTr("Couldn't resolve Region")
                requestDetermined.enabled = false
            }
        })
    }

    Python {
        id: python

        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl('.'))
            importModule('regions', function () {})
            importModule('regionmap', function () {})
        }

        onError: console.log('python error: ' + traceback)
    }
}
