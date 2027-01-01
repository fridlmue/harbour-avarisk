![avaRiskLogo](icons/86x86/harbour-avarisk.png)

# avaRisk
SailfishOS Client for EAWS Avalanche Bulletins.

[![Latest release](https://img.shields.io/github/v/release/fridlmue/harbour-avarisk)](https://github.com/fridlmue/harbour-avarisk/releases)
[![SFOS](https://img.shields.io/badge/SailfishOS-OpenRepos-1CA198)](https://openrepos.net/content/fridl/avarisk-avalanche-bulletins)

Screenshots are available [here][screenshots].

## pyAvaCore - download and parse [EAWS](https://www.avalanches.org/) avalanche bulletins
The Python core of avaRisk - pyAvaCore - moved to an external repository at https://gitlab.com/albina-euregio/pyAvaCore. PyAvaCore is used to download and parse the avalanche bulletins from the different warning services in a common object. From Version 0.8 the Python-Code will be used from this project. Core component development and adding new Regions will be tracked there.

The bulletin view is based on the CAAMLv6 bulletins provided by pyAvaCore. The bundled versions are listed in [dep_info.txt](qml/pages/dep_info.txt). pyAvaCore requires Python 3.9 or newer.

## eaws-regions - micro regions and their names
The lists of micro regions and their names are taken from https://gitlab.com/eaws/eaws-regions. The files are bundled unmodified and can be updated with `scripts/update-eaws-regions.sh`. Corrections and translations of region names should be contributed there.

## Download and Install
- avaRisk can be found and installed from openrepos. (https://openrepos.net/content/fridl/avarisk-avalanche-bulletins)
- avaRisk can be found and installed from the Jolla Store/Sailfish Harbour. (https://harbour.jolla.com/)
- avaRisk is available in the CHUM repository for SFOS.

## Supported Regions
At the moment the following regions are supported:

Andorra (danger ratings only)

Austria:
- Tyrol (EN/DE/FR)
- Carinthia (DE)
- Oberöstereich (DE)
- Niederösterreich (DE)
- Salzburg (EN/DE)
- Styria (EN/DE)
- Vorarlberg (EN/DE)

Czech Republic (CZ)

Finland (danger ratings only)

France (FR)

Germany:
- Bavaria (EN/DE)

Iceland (EN)

Italy:
- Aosta Valley (EN/DE/FR)
- Friuli Venezia Giulia (EN/DE/FR)
- Livigno (danger ratings and avalanche problems only)
- Lombardy (EN/DE/FR)
- Marche (EN/DE/FR)
- Piedmont (EN/DE/FR)
- South Tyrol (EN/DE)
- Trentino (EN/DE)
- Veneto (EN/DE/FR)
- Meteomont Carabinieri (danger ratings and avalanche problems only)

Liechtenstein (EN/DE)

Norway (EN (partly))

Poland (PL, Tatras also EN)

Romania

Slovakia (SK/EN)

Spain:
- Aragon (EN/DE/FR)
- Catalonia (CA/ES)
- Val d'Aran (EN/DE/FR)
- Other regions (ES)

Sweden (SE)

Switzerland (EN/DE/FR)

Slovenia (Si)

Ukraine

United Kingdom: Scotland (EN)

### Additional Regions:
The bulletins are downloaded by [pyAvaCore](https://gitlab.com/albina-euregio/pyAvaCore), which converts them to [CAAMLv6](http://caaml.org/Schemas/BulletinEAWS/v6.0/json/CAAMLv6_BulletinEAWS.json). The region names and borders are taken from [eaws-regions](https://gitlab.com/eaws/eaws-regions). All regions supported by pyAvaCore are available in the app, so another region has to be added there first. Please create an Issue if a region is missing or not shown correctly.

## Know-How
The Know-How pages show https://avalanche.report/education in a WebView. The website needs SailfishOS 5.2 or later (Gecko 115), the pages stay empty with older versions. The WebView is optional, the app shows the link to the page on devices without it. As the package requires the WebView by default, build it with `sfdk build -- --without webview` for devices which don't offer it (e.g. Commodore Callback 8020).

## Translation

For Tyrol, South Tirol, Trentino and Val d'Aran the Bulletins are available in much more language versions (ES, FR, IT, CA and OC). But I'm not able to translate the App to these Languages. So if someone can translate the Translation-Strings it is possible to make full localized versions of those languages for the named regions. The region names for the sub regions also could be translated. The names can be found here: https://avalanche.report/education/handbook and for Val d'Aran here: https://gitlab.com/albina-euregio/albina-admin-gui/-/blob/master/src/app/regions/regions.aran.geojson.json. If someone want to help with a translation please create an Issue. I'm happy to support for any kind of questions. 

Translation is done on Transifex: https://www.transifex.com/avarisk/harbour-avarisk
Englisch is 'Englisch_US', Source language is set to 'Englisch' but in fact has the local names of all the regions. 

## License
Licensed under GNU GPLv3

## Contact
avarisk(at)10hoch-6.de

## Credits
Assets have been taken from https://avalanche.report / https://gitlab.com/albina-euregio/albina-website (licensed under AGPL-3.0). The elevation and aspect icons are drawn by the app in the style of this website. It is great, that they started with providing high quality Avalanche Risk Assessments in a common open format in the international ALBINA project.
Many thanks to the "CROSSRISK" project partners (in particular ZAMG https://www.zamg.ac.at/) for providing unifyed data at https://www.avalanche-warnings.eu/. 
Big thanks to all the Avalanche Warning Services who provide the data open and for the great work they do and EAWS (https://www.avalanches.org/) for the standardization efforts.
The map uses borders and places of [Natural Earth](https://www.naturalearthdata.com/) (public domain), region borders of [eaws-regions](https://gitlab.com/eaws/eaws-regions) (CC0) and the daily danger levels of https://avalanche.report.

[screenshots]: https://github.com/fridlmue/harbour-avarisk/tree/main/screenshots
