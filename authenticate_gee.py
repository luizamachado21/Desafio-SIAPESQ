#!/usr/bin/env python
"""
Script para autenticar no Google Earth Engine.
Execute: py authenticate_gee.py
"""

import ee
import os
import sys

ee.Authenticate(force=True)
ee.Initialize(project='siapesq-desafio') ## SUBSTUTUIR PELO PROJETO DO USUÁRIO 

