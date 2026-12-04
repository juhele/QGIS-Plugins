# -*- coding: utf-8 -*-
def classFactory(iface):
    from .plugin import RMNDataLoaderPlugin
    return RMNDataLoaderPlugin(iface)