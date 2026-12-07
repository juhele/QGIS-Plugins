# -*- coding: utf-8 -*-
from .czechia import CzechiaLoader
from .slovakia import SlovakiaLoader
from .poland import PolandLoader
from .ukraine import UkraineLoader
from .germany import GermanyLoader
from .austria import AustriaLoader
from .hungary import HungaryLoader

AVAILABLE_LOADERS = [
    CzechiaLoader(),
    SlovakiaLoader(),
    PolandLoader(),
    UkraineLoader(),
    GermanyLoader(),
    AustriaLoader(),
    HungaryLoader(),
]
