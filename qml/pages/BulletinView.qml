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
import io.thp.pyotherside 1.5
import org.freedesktop.contextkit 1.0

// Shows the avalanche bulletin of a region. "bulletin" is a CAAMLv6 bulletin, see
// http://caaml.org/Schemas/BulletinEAWS/v6.0/json/CAAMLv6_BulletinEAWS.json
// Empty elements are omitted by pyAvaCore, so every element may be undefined.
Page {
    id: mainView
    property string regionID
    property string regionName
    property string country
    property string macroRegion
    property string connection

    property var bulletin: null
    readonly property bool hasBulletin: bulletin !== null
    readonly property var periods: hasBulletin ? getPeriods(bulletin) : []

    property bool connectionOnceUpdated: false
    property bool requested: false
    property bool cached: false
    property bool expired: false
    property bool busy: false
    property string bulletinJson: ""
    property var requestTime: null
    property string statusText: qsTr("Downloading...")

    readonly property var dangerValues: {
        "no_rating": 0,
        "no_snow": 0,
        "low": 1,
        "moderate": 2,
        "considerable": 3,
        "high": 4,
        "very_high": 5
    }

    function dangerLevelText(danger) {
        switch (danger.level) {
        case 1: return qsTr("low")
        case 2: return qsTr("moderate")
        case 3: return qsTr("considerable")
        case 4: return qsTr("high")
        case 5: return qsTr("very high")
        }
        return danger.noSnow ? qsTr("no snow") : qsTr("no rating")
    }

    function problemText(problemType) {
        switch (problemType) {
        case "new_snow": return qsTr("New snow")
        case "wind_slab": return qsTr("Wind slab")
        case "persistent_weak_layers": return qsTr("Persistent weak layers")
        case "wet_snow": return qsTr("Wet snow")
        case "gliding_snow": return qsTr("Gliding snow")
        case "cornices": return qsTr("Cornices")
        case "favourable_situation": return qsTr("Favourable situation")
        case "no_distinct_avalanche_problem": return qsTr("No distinct avalanche problem")
        }
        return problemType || ""
    }

    function problemIcon(problemType) {
        switch (problemType) {
        case "wind_slab":
            return "qrc:///res/avalanche-situations/wind_drifted_snow.png"
        case "new_snow":
        case "persistent_weak_layers":
        case "wet_snow":
        case "gliding_snow":
        case "favourable_situation":
            return "qrc:///res/avalanche-situations/" + problemType + ".png"
        }
        return ""
    }

    function periodText(period) {
        switch (period) {
        case "earlier": return qsTr("First part of the day")
        case "later": return qsTr("Second part of the day")
        }
        return ""
    }

    // ["all_day"], or ["earlier", "later"] if the situation changes during the day
    function getPeriods(bulletin) {
        var elements = (bulletin.dangerRatings || []).concat(bulletin.avalancheProblems || [])
        for (var i = 0; i < elements.length; i++) {
            if (elements[i].validTimePeriod === "earlier" || elements[i].validTimePeriod === "later") {
                return ["earlier", "later"]
            }
        }
        return ["all_day"]
    }

    function filterPeriod(elements, period) {
        return (elements || []).filter(function(element) {
            var elementPeriod = element.validTimePeriod || "all_day"
            return period === "all_day" || elementPeriod === "all_day" || elementPeriod === period
        })
    }

    // Summarizes the danger ratings: highest level in total, below and above the elevation limit
    function getDanger(bulletin, period) {
        var ratings = filterPeriod(bulletin.dangerRatings, period)
        var danger = {"level": 0, "low": 0, "high": 0, "elevation": null, "aspects": [], "noSnow": false}

        ratings.forEach(function(rating) {
            var level = dangerValues[rating.mainValue] || 0
            var elevation = rating.elevation || {}
            danger.level = Math.max(danger.level, level)
            if (rating.mainValue === "no_snow") {
                danger.noSnow = true
            }
            if (elevation.lowerBound || !elevation.upperBound) {
                danger.high = Math.max(danger.high, level)
            }
            if (!elevation.lowerBound) {
                danger.low = Math.max(danger.low, level)
            }
            // the limit is preferably given by the rating for the high elevations
            var isLimit = elevation.lowerBound && !elevation.upperBound
            if (isLimit || (elevation.upperBound && !danger.elevation)) {
                danger.elevation = elevation
            }
            (rating.aspects || []).forEach(function(aspect) {
                if (danger.aspects.indexOf(aspect) === -1) {
                    danger.aspects.push(aspect)
                }
            })
        })
        return danger
    }

    function boundText(bound) {
        return String(bound).toLowerCase() === "treeline" ? qsTr("treeline") : bound + " m"
    }

    function elevationText(elevation) {
        if (elevation && elevation.lowerBound && elevation.upperBound) {
            return qsTr("between %1 and %2").arg(boundText(elevation.lowerBound)).arg(boundText(elevation.upperBound))
        } else if (elevation && elevation.lowerBound) {
            return boundText(elevation.lowerBound)
        } else if (elevation && elevation.upperBound) {
            return boundText(elevation.upperBound)
        }
        return qsTr("entire range")
    }

    function elevationRange(elevation) {
        var range = "all"
        if (elevation && elevation.lowerBound && elevation.upperBound) {
            range = "middle"
        } else if (elevation && elevation.lowerBound) {
            range = "above"
        } else if (elevation && elevation.upperBound) {
            range = "below"
        }
        return range
    }

    function formatTime(time) {
        return time ? Qt.formatDateTime(new Date(time), Qt.SystemLocaleShortDate) : ""
    }

    function updateCover() {
        // worst case of all periods
        var worst = periods.map(function(period) {
            return getDanger(bulletin, period)
        }).reduce(function(a, b) {
            return {
                "level": Math.max(a.level, b.level),
                "low": Math.max(a.low, b.low),
                "high": Math.max(a.high, b.high),
                "noSnow": a.noSnow || b.noSnow,
                "elevation": b.level > a.level ? (b.elevation || a.elevation) : (a.elevation || b.elevation)
            }
        })

        coverExchange.country = country
        coverExchange.region = macroRegion
        coverExchange.microRegion = regionName
        coverExchange.levelText = worst.level > 0 ? qsTr("LEVEL") : dangerLevelText(worst)
        coverExchange.dangerMain = worst.level
        coverExchange.dangerH = worst.high
        coverExchange.dangerL = worst.low
        coverExchange.validHeight = elevationText(worst.elevation)
        coverExchange.validUntil = getEndTime()
    }

    function getEndTime() {
        return (hasBulletin && bulletin.validTime && bulletin.validTime.endTime) || null
    }

    function checkExpired() {
        var endTime = getEndTime()
        expired = !!endTime && new Date(endTime) < new Date()
    }

    // Requests the bulletin again, if the page was left open for a while
    function refresh() {
        checkExpired()
        var minutes = (new Date() - requestTime) / 60000
        if (!busy && (minutes >= 60 || (minutes >= 5 && (expired || !hasBulletin)))) {
            python.requestBulletin()
        }
    }

    Connections {
        target: Qt.application
        onActiveChanged: if (Qt.application.active && requested && status === PageStatus.Active) refresh()
    }

    Timer {
        interval: 60000
        repeat: true
        running: hasBulletin
        onTriggered: checkExpired()
    }

    ContextProperty {
       key: "Internet.NetworkState"
       onValueChanged: {
           if (connection == "" || connectionOnceUpdated) {
               connection = value
               connectionOnceUpdated = true
           }
           if (connection == "connected") {
               connectionOnceUpdated = true
           }
       }
    }

    onStatusChanged: {
        if (status === PageStatus.Activating) {
            if (requested) {
                refresh()
            } else {
                requested = true
                python.requestBulletin()
            }
        }
    }

    BusyIndicator {
        size: BusyIndicatorSize.Large
        anchors.centerIn: parent
        running: busy
    }

    // Aspects and elevation of a danger rating or an avalanche problem
    Component {
        id: locationComponent

        Row {
            property var aspects: []
            property var elevation: null

            spacing: Theme.paddingMedium

            AspectIcon {
                visible: parent.aspects.length > 0
                aspects: parent.aspects
            }

            ElevationIcon {
                visible: elevation !== null
                range: elevationRange(elevation)
                lowerText: elevation && elevation.lowerBound ? boundText(elevation.lowerBound) : ""
                upperText: elevation && elevation.upperBound ? boundText(elevation.upperBound) : ""
            }

            Label {
                visible: elevation !== null && elevationRange(elevation) === "all"
                anchors.verticalCenter: parent.verticalCenter
                text: elevationText(elevation)
                font.pixelSize: Theme.fontSizeSmall
            }
        }
    }

    SilicaFlickable {
        anchors.fill: parent
        contentHeight: column.height
        bottomMargin: Theme.paddingSmall

        VerticalScrollDecorator {}

        PullDownMenu {
            MenuItem {
                readonly property bool isFavorite: favorites.contains(regionID)

                text: isFavorite ? qsTr("Remove from favorites") : qsTr("Add to favorites")
                onDelayedClick: isFavorite ? favorites.remove(regionID) : favorites.add(regionID)
            }
            MenuItem {
                text: qsTr("Reload")
                visible: connection == "connected"
                onClicked: python.requestBulletin()
            }
            MenuItem {
                text: qsTr("Know-How")
                onClicked: pageStack.push(Qt.resolvedUrl("Education.qml"))
            }
        }

        Column {
            id: column
            spacing: Theme.paddingSmall
            width: parent.width

            PageHeader {
                description: qsTr("Report")
                title: regionName
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: !hasBulletin
                text: statusText
                font.pixelSize: Theme.fontSizeLarge
                wrapMode: Text.Wrap
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: hasBulletin && cached
                text: qsTr("Offline Report - Check Validity Date")
                wrapMode: Text.Wrap
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: hasBulletin && expired
                text: qsTr("This report is no longer valid!")
                color: Theme.highlightColor
                wrapMode: Text.Wrap
            }

            // Valid time interval
            SectionHeader {
                visible: hasBulletin
                text: qsTr("Valid time interval")
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: hasBulletin && !!bulletin.publicationTime
                text: visible ? qsTr("Report from") + ": " + formatTime(bulletin.publicationTime) : ""
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.Wrap
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: hasBulletin && !!bulletin.validTime
                text: visible ? formatTime(bulletin.validTime.startTime) + " - " + formatTime(bulletin.validTime.endTime) : ""
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.Wrap
            }

            // Danger ratings and avalanche problems, separately for each period of the day
            Repeater {
                model: periods

                Column {
                    id: periodColumn
                    readonly property string period: modelData
                    readonly property var danger: getDanger(bulletin, period)
                    readonly property var problems: filterPeriod(bulletin.avalancheProblems, period)

                    width: column.width
                    spacing: Theme.paddingSmall

                    Label {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        visible: text !== ""
                        text: periodText(period)
                        color: Theme.highlightColor
                        font.pixelSize: Theme.fontSizeLarge
                        wrapMode: Text.Wrap
                    }

                    // Danger level
                    SectionHeader {
                        text: qsTr("Danger Level")
                    }
                    Row {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        spacing: Theme.paddingMedium

                        Image {
                            id: dangerIcon
                            visible: danger.level > 0
                            source: visible ? "qrc:///res/danger-levels/level_" + danger.level + ".png" : ""
                            width: Theme.iconSizeLarge
                            height: sourceSize.width > 0 ? width * sourceSize.height / sourceSize.width : 0
                        }
                        Label {
                            anchors.verticalCenter: parent.verticalCenter
                            width: parent.width - dangerIcon.width - parent.spacing
                            text: dangerLevelText(danger)
                            font.pixelSize: Theme.fontSizeLarge
                            wrapMode: Text.Wrap
                        }
                    }

                    // Danger level by elevation
                    SectionHeader {
                        visible: danger.low !== danger.high
                        text: qsTr("Elevation Data")
                    }
                    ElevationIcon {
                        x: Theme.horizontalPageMargin
                        visible: danger.low !== danger.high
                        low: danger.low
                        high: danger.high
                        lowerText: elevationText(danger.elevation)
                        fontSize: Theme.fontSizeMedium
                    }

                    // Avalanche prone locations, if not given by the avalanche problems
                    SectionHeader {
                        visible: proneLocations.visible
                        text: qsTr("Avalanche prone locations")
                    }
                    Loader {
                        id: proneLocations
                        x: Theme.horizontalPageMargin
                        visible: problems.length === 0 && danger.aspects.length > 0
                        active: visible
                        sourceComponent: locationComponent
                        onLoaded: {
                            item.aspects = danger.aspects
                            item.elevation = danger.elevation
                        }
                    }

                    // Avalanche problems
                    SectionHeader {
                        visible: problems.length > 0
                        text: qsTr("Avalanche Problem")
                    }
                    Repeater {
                        model: problems

                        Column {
                            readonly property var problem: modelData

                            width: periodColumn.width
                            spacing: Theme.paddingSmall

                            Label {
                                x: Theme.horizontalPageMargin
                                width: parent.width - 2 * x
                                text: problemText(problem.problemType)
                                wrapMode: Text.Wrap
                            }
                            Row {
                                x: Theme.horizontalPageMargin
                                spacing: Theme.paddingMedium

                                Image {
                                    visible: source != ""
                                    source: problemIcon(problem.problemType)
                                    width: Theme.iconSizeLarge
                                    height: Theme.iconSizeLarge
                                }
                                Loader {
                                    sourceComponent: locationComponent
                                    onLoaded: {
                                        item.aspects = problem.aspects || []
                                        item.elevation = problem.elevation || null
                                    }
                                }
                            }
                            TextSection {
                                texts: ({"comment": problem.comment})
                            }
                        }
                    }
                }
            }

            // Texts
            TextSection {
                texts: hasBulletin ? {"highlights": bulletin.highlights} : null
            }
            TextSection {
                title: qsTr("Danger Description")
                texts: hasBulletin ? bulletin.avalancheActivity : null
            }
            TextSection {
                title: qsTr("Snowpack Description")
                texts: hasBulletin ? bulletin.snowpackStructure : null
            }
            TextSection {
                title: qsTr("Travel Advisory")
                texts: hasBulletin ? bulletin.travelAdvisory : null
            }
            TextSection {
                title: qsTr("Weather Review")
                texts: hasBulletin ? bulletin.weatherReview : null
            }
            TextSection {
                title: qsTr("Weather Forecast")
                texts: hasBulletin ? bulletin.weatherForecast : null
            }
            Repeater {
                model: (hasBulletin && bulletin.tendency) ? bulletin.tendency : []
                TextSection {
                    title: index === 0 ? qsTr("Tendency") : ""
                    texts: modelData
                }
            }

            // Provider
            LinkedLabel {
                readonly property var provider: (hasBulletin && bulletin.source && bulletin.source.provider) || {}

                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                plainText: [provider.name, provider.website].filter(function(text) { return !!text }).join("\n")
                font.pixelSize: Theme.fontSizeExtraSmall
                wrapMode: Text.Wrap
            }
        }
    }

    Python {
        id: python

        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl('.'));
            importModule('pyCore', function () {});
        }

        function requestBulletin() {
            // the state may be unknown yet; failed downloads fall back to the cache anyway
            var online = connection == "connected" || connection == ""
            busy = true
            requestTime = new Date()
            statusText = qsTr("Downloading...")

            call('pyCore.get_bulletin', [regionID, Qt.locale().name, StandardPaths.cache, online], function(json) {
                busy = false
                var result = json ? JSON.parse(json) : {}

                if (result.bulletin) {
                    cached = result.cached
                    // keep the scroll position if nothing changed
                    var text = JSON.stringify(result.bulletin)
                    if (text !== bulletinJson) {
                        bulletinJson = text
                        bulletin = result.bulletin
                    }
                    checkExpired()
                    updateCover()
                } else {
                    bulletin = null
                    bulletinJson = ""
                    statusText = online ? qsTr("Maybe no report is provided for this region at the moment.")
                                        : qsTr("No Internet connection and no report cached for this region")
                }
            });
        }

        onError: {
            // when an exception is raised, this error handler will be called
            console.log('python error: ' + traceback);
            busy = false
            statusText = qsTr("Report could not be requested")
        }
    }

    Image {
        id: bgImg
        asynchronous: true
        fillMode: Image.PreserveAspectFit
        opacity: 0.05
        source: "qrc:///res/bg_" + ( Theme.colorScheme ? "light" : "dark" ) + "_page.svg"
        anchors {
            left: parent.left
            bottom: parent.bottom
        }
    }
}
