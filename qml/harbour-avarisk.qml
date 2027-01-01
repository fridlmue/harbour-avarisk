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

import QtQuick 2.0
import Sailfish.Silica 1.0
import "pages"

ApplicationWindow
{
    initialPage: Component { FirstPage { } }
    cover: Qt.resolvedUrl("cover/CoverPage.qml")
    allowedOrientations: defaultAllowedOrientations

    Item {
        id: coverExchange
        property var country: "avaRisk"
        property var region: ""
        property var microRegion: ""
        property var levelText: ""
        property var dangerMain: ""
        property var dangerH: ""
        property var dangerL: ""
        property var validHeight: ""
        property var validUntil: null
        property bool expired: false

        function checkExpired() {
            expired = !!validUntil && new Date(validUntil) < new Date()
        }

        onValidUntilChanged: checkExpired()
    }

    // The cover stays visible for a long time, so the validity has to be checked regularly
    Timer {
        interval: 60000
        repeat: true
        running: !!coverExchange.validUntil
        onTriggered: coverExchange.checkExpired()
    }

    Favorites {
        id: favorites
    }

}
