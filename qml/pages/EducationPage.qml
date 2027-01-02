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
import Sailfish.WebView 1.0

// Shows a page of https://avalanche.report without its navigation
WebViewPage {
    id: page

    property string topic
    property string address

    WebViewFlickable {
        id: flickable

        anchors.fill: parent

        header: PageHeader {
            title: topic
        }

        webView.url: page.address + "?headless=1"

        PullDownMenu {
            MenuItem {
                text: qsTr("Open in browser")
                onClicked: Qt.openUrlExternally(page.address)
            }
            MenuItem {
                text: qsTr("Reload")
                onClicked: flickable.webView.reload()
            }
            MenuItem {
                visible: flickable.webView.canGoBack
                text: qsTr("Previous page")
                onClicked: flickable.webView.goBack()
            }
        }
    }

    BusyIndicator {
        size: BusyIndicatorSize.Large
        anchors.centerIn: parent
        running: flickable.webView.loading
    }
}
