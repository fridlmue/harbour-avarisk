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

// Shows a CAAMLv6 "Texts" element (highlights and comment). Hidden if there is no text.
Column {
    property string title
    property var texts

    readonly property string highlights: (texts && texts.highlights) ? prepare(texts.highlights) : ""
    readonly property string comment: (texts && texts.comment) ? prepare(texts.comment) : ""

    // Text.StyledText does not support <div>
    function prepare(text) {
        return text.replace(/<div[^>]*>/gi, "").replace(/<\/div>/gi, "<br/>")
    }

    width: parent.width
    spacing: Theme.paddingSmall
    visible: highlights !== "" || comment !== ""

    SectionHeader {
        text: title
        visible: title !== ""
    }

    Label {
        x: Theme.horizontalPageMargin
        width: parent.width - 2 * x
        visible: highlights !== ""
        text: highlights
        font.pixelSize: Theme.fontSizeMedium
        wrapMode: Text.Wrap
    }

    Label {
        x: Theme.horizontalPageMargin
        width: parent.width - 2 * x
        visible: comment !== ""
        text: comment
        font.pixelSize: Theme.fontSizeSmall
        wrapMode: Text.Wrap
    }
}
