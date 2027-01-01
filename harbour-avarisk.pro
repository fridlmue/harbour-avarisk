# NOTICE:
#
# Application name defined in TARGET has a corresponding QML filename.
# If name defined in TARGET is changed, the following needs to be done
# to match new name:
#   - corresponding QML filename must be changed
#   - desktop icon filename must be changed
#   - desktop filename must be changed
#   - icon definition filename in desktop file must be changed
#   - translation filenames have to be changed

# The name of your application
TARGET = harbour-avarisk

CONFIG += sailfishapp

SOURCES += src/harbour-avarisk.cpp

DISTFILES += qml/harbour-avarisk.qml \
    qml/cover/CoverPage.qml \
    qml/pages/AspectIcon.qml \
    qml/pages/BulletinView.qml \
    qml/pages/Education.qml \
    qml/pages/EducationLinkPage.qml \
    qml/pages/EducationPage.qml \
    qml/pages/ElevationIcon.qml \
    qml/pages/FavoriteItem.qml \
    qml/pages/Favorites.qml \
    qml/pages/FirstPage.qml \
    qml/pages/MapCanvas.qml \
    qml/pages/MapPage.qml \
    qml/pages/TextSection.qml \
    qml/pages/pyCore.py \
    qml/pages/favorites.py \
    qml/pages/regionmap.py \
    qml/pages/regions.py \
    qml/pages/map.json \
    qml/pages/avacore/*.py \
    qml/pages/avacore/*.json \
    qml/pages/avacore/png/*.py \
    res/avalanche-situations/drifting_snow.png \
    res/avalanche-situations/favourable_situation.png \
    res/avalanche-situations/gliding_snow.png \
    res/avalanche-situations/new_snow.png \
    res/avalanche-situations/old_snow.png \
    res/avalanche-situations/wet_snow.png \
    res/bg.svg \
    res/bg_dark.svg \
    res/bg_dark_page.svg \
    res/bg_light.svg \
    res/bg_light_page.svg \
    res/danger-levels/level_1.png \
    res/danger-levels/level_2.png \
    res/danger-levels/level_3.png \
    res/danger-levels/level_4.png \
    res/danger-levels/level_5.png \
    res/harbour-avarisk.png \
    rpm/harbour-avarisk.changes.in \
    rpm/harbour-avarisk.changes.run.in \
    rpm/harbour-avarisk.spec \
    rpm/harbour-avarisk.yaml \
    translations/*.ts \
    harbour-avarisk.desktop

SAILFISHAPP_ICONS = 86x86 108x108 128x128 172x172

# to disable building translations every time, comment out the
# following CONFIG line
CONFIG += sailfishapp_i18n

# German translation is enabled as an example. If you aren't
# planning to localize your app, remember to comment out the
# following TRANSLATIONS line. And also do not forget to
# modify the localized app name in the the .desktop file.
TRANSLATIONS += translations/harbour-avarisk-de.ts
TRANSLATIONS += translations/harbour-avarisk-fr.ts
TRANSLATIONS += translations/harbour-avarisk.ts

RESOURCES += \
    res.qrc
