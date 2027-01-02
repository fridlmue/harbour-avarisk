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

import QtQuick 2.6
import Sailfish.Silica 1.0

Page {

    // topics in the order of https://avalanche.report/education
    readonly property var topics: [
        {"topic": qsTr("Danger Scale"), "subPage": "danger-scale",
         "description": qsTr("What is an avalanche danger scale?")},
        {"topic": qsTr("Avalanche Problems"), "subPage": "avalanche-problems",
         "description": qsTr("How do they occur in the terrain?")},
        {"topic": qsTr("Danger Patterns"), "subPage": "danger-patterns",
         "description": qsTr("10 typical, repetitive and usually obvious danger situations")},
        {"topic": qsTr("EAWS Matrix"), "subPage": "matrix",
         "description": qsTr("Determining avalanche danger in an objective way")},
        {"topic": qsTr("Snowpack Stability"), "subPage": "snowpack-stability",
         "description": qsTr("The four classes of snowpack stability")},
        {"topic": qsTr("Frequency"), "subPage": "frequency",
         "description": qsTr("The four classes of frequency")},
        {"topic": qsTr("Avalanche Sizes"), "subPage": "avalanche-sizes",
         "description": qsTr("The five classes of avalanche sizes")},
        {"topic": qsTr("Workflow"), "subPage": "workflow",
         "description": qsTr("Unifying the ways of working")},
        {"topic": qsTr("Handbook"), "subPage": "handbook",
         "description": qsTr("Possibilities and limits of the avalanche report")},
        {"topic": qsTr("Spatial and Temporal Scale"), "subPage": "spatio-temporal-scale",
         "description": qsTr("What's the scale?")},
        {"topic": qsTr("Glossary"), "subPage": "glossary",
         "description": qsTr("The world's largest glossary on snow and avalanches")}
    ]

    // The WebView is an optional package since SFOS 5.3, show a notice with the address without it
    function openTopic(topic, subPage) {
        var url = Qt.resolvedUrl("EducationPage.qml")
        var component = Qt.createComponent(url)
        if (component.status === Component.Error) {
            console.warn(component.errorString())
            url = Qt.resolvedUrl("EducationLinkPage.qml")
        }
        pageStack.push(url, { "topic": topic, "address": address(subPage) })
    }

    // The website uses one host per language
    function address(subPage) {
        var hosts = {
            "ca": "ca.avalanche.report",
            "de": "lawinen.report",
            "es": "es.avalanche.report",
            "fr": "fr.avalanche.report",
            "it": "valanghe.report",
            "oc": "oc.avalanche.report",
            "sl": "sl.avalanche.report"
        }
        var host = hosts[Qt.locale().name.substring(0, 2)] || "avalanche.report"
        return "https://" + host + "/education/" + subPage
    }

    SilicaListView {
        VerticalScrollDecorator {}

        model: topics

        anchors.fill: parent
        header: PageHeader {
            title: qsTr("Avalanche Know-How")
            description: qsTr("Displays know-how from avalanche.report")
        }

        delegate: BackgroundItem {
            id: delegate

            height: labels.height + 2 * Theme.paddingMedium
            onClicked: openTopic(modelData.topic, modelData.subPage)

            Column {
                id: labels
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                anchors.verticalCenter: parent.verticalCenter

                Label {
                    width: parent.width
                    text: modelData.topic
                    truncationMode: TruncationMode.Fade
                    color: delegate.highlighted ? Theme.highlightColor : Theme.primaryColor
                }
                Label {
                    width: parent.width
                    text: modelData.description
                    wrapMode: Text.Wrap
                    font.pixelSize: Theme.fontSizeExtraSmall
                    color: delegate.highlighted ? Theme.secondaryHighlightColor : Theme.secondaryColor
                }
            }
        }

        footer: Label {
            x: Theme.horizontalPageMargin
            width: parent.width - 2 * x
            topPadding: Theme.paddingLarge
            bottomPadding: Theme.paddingLarge
            wrapMode: Text.Wrap
            text: qsTr("Update your Avalanche Knowledge by visiting the Education pages on www.avalanche.report by the Avalanche Warning Services of Tirol, Südtirol and Trentino.")
            font.pixelSize: Theme.fontSizeSmall
        }
    }

    Image {
        id: bgImg
        asynchronous: true
        fillMode: Image.PreserveAspectFit
        opacity: 0.05
        source: "qrc:///res/bg_" + ( Theme.colorScheme ? "light" : "dark" ) + "_page.svg"
        anchors {
            centerIn: parent
        }
    }


}
