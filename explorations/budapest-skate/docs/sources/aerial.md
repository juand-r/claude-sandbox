# The city from straight above

Two series of aerial photographs of the Lechner Knowledge Center (Lechner Non-profit Ltd., the Hungarian state body for mapping), loaded by `pipeline/ortho.py` into `RAW/ortho`.

| year | fineness | how it comes | what it is good for |
|---|---|---|---|
| 2016 (summer) | 40 cm for each pixel | packages of 6 x 4 km, `https://inspire.lechnerkozpont.hu/inspire/hvd/ortho2016/manifest.json`; 24 of 1,589 cover the city | colour, covering and form of each roof; what courtyards, gardens and squares are covered with |
| 2025 | 2.5 m for each pixel | map service, `https://inspire.lechnerkozpont.hu/geoservices/orthoimagery_2025/service` | which roofs have changed since 2016 |

## Licence

Both are CC BY 4.0. The record of the 2016 pictures, read on 28 December 2026
([address](https://inspire.lechnerkozpont.hu/geonetwork/srv/eng/csw?service=CSW&request=GetRecordById&version=2.0.2&outputSchema=http://www.isotc211.org/2005/gmd&elementSetName=full&id=0eb1013a-89e4-444d-bad2-1779155643af)):

> Orthophoto 2016: 0.4 m/pixel EOV full-resolution data and 2.5 m / 12.5 m overview products are published for reuse under CC BY 4.0. Please credit Lechner Knowledge Center and indicate changes. The historical 10-year restriction in previous documentation does not apply to this pilot distribution.

The record of the yearly series says the same for its 2.5 m pictures, and that finer pictures of newer years are not covered.

Credit that the record asks for when something is made from the pictures (it has to stand on the page of credits, with a link to the text of the licence, https://creativecommons.org/licenses/by/4.0/):

> Based on geospatial data provided by Lechner Knowledge Center, modified by [name]. The original source data are licensed under CC BY 4.0.

For [name] write "the makers of Pamacs"; the name of the person who ordered the game stays out unless the person says otherwise.

**A doubt that remains.** The Hungarian act on surveying (Act XLVI of 2012, section 6/A (1)) asks for a permit when state base data are published or shown in public. On the other side stand the plain words of the licence, which allows sharing and changing for any purpose, and EU regulation 2023/138, which wants such pictures to be released under CC BY 4.0 or something freer.
The game shows no part of the pictures. It contains one colour and one kind of covering for each roof, and the kind of ground for each yard.

## Manners

robots.txt allows everything and asks for 10 seconds between two requests; the terms ask for at most two downloads at once. `ortho.py` keeps to one request in 10 seconds.
