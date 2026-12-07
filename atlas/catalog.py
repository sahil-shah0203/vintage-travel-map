"""Cartographic reference data: names, abbreviations, oceans, seas and popular travel cities."""

# Display names where Natural Earth's is too long or too formal.
NAMES = {'USA': 'UNITED STATES', 'COD': 'D.R. CONGO', 'COG': 'CONGO', 'CAF': 'CENTRAL AFRICAN REP.',
         'BIH': 'BOSNIA & HERZ.', 'GBR': 'UNITED KINGDOM', 'ARE': 'U.A.E.', 'DOM': 'DOMINICAN REP.',
         'MKD': 'N. MACEDONIA', 'SWZ': 'ESWATINI', 'TTO': 'TRINIDAD & TOBAGO', 'PNG': 'PAPUA NEW GUINEA',
         'GNQ': 'EQ. GUINEA', 'SAH': 'W. SAHARA', 'CIV': 'CÔTE D’IVOIRE', 'TLS': 'TIMOR-LESTE',
         'LCA': 'ST. LUCIA', 'BHS': 'THE BAHAMAS', 'CYM': 'CAYMAN IS.', 'TCA': 'TURKS & CAICOS',
         'PRI': 'PUERTO RICO', 'PYF': 'FRENCH POLYNESIA', 'CZE': 'CZECHIA', 'SDS': 'SOUTH SUDAN',
         'KOR': 'SOUTH KOREA', 'PRK': 'NORTH KOREA', 'BFA': 'BURKINA FASO', 'TUR': 'TURKEY',
         'GRL': 'GREENLAND', 'RUS': 'RUSSIA', 'CHN': 'CHINA', 'LAO': 'LAOS', 'VNM': 'VIETNAM',
         'MDA': 'MOLDOVA', 'SYR': 'SYRIA', 'IRN': 'IRAN', 'BRN': 'BRUNEI', 'FJI': 'FIJI',
         'ABW': 'ARUBA', 'CUW': 'CURAÇAO', 'BMU': 'BERMUDA', 'MDV': 'MALDIVES', 'MUS': 'MAURITIUS',
         'SYC': 'SEYCHELLES', 'BRB': 'BARBADOS', 'CPV': 'CAPE VERDE', 'KOS': 'KOSOVO',
         'TZA': 'TANZANIA', 'BOL': 'BOLIVIA', 'VEN': 'VENEZUELA', 'FLK': 'FALKLAND IS.'}

# Standard atlas abbreviations, used only if the full name cannot fit at the same size.
ABBR = {'NLD': 'NETH.', 'BEL': 'BELG.', 'CHE': 'SWITZ.', 'AUT': 'AUST.', 'LUX': 'LUX.',
        'SVK': 'SLVK.', 'SVN': 'SLOV.', 'HRV': 'CRO.', 'BIH': 'BOS.', 'MNE': 'MONT.', 'ALB': 'ALB.',
        'MKD': 'N. MAC.', 'KOS': 'KOS.', 'MDA': 'MOL.', 'EST': 'EST.', 'LVA': 'LAT.', 'LTU': 'LITH.',
        'SRB': 'SERB.', 'CZE': 'CZ.', 'HUN': 'HUNG.', 'BGR': 'BULG.', 'DNK': 'DEN.', 'ARM': 'ARM.',
        'AZE': 'AZER.', 'GEO': 'GEOR.', 'ISR': 'ISR.', 'LBN': 'LEB.', 'JOR': 'JOR.', 'KWT': 'KUW.',
        'ARE': 'U.A.E.', 'TJK': 'TAJ.', 'KGZ': 'KYRG.', 'RWA': 'RWA.', 'BDI': 'BUR.', 'ERI': 'ERI.',
        'DJI': 'DJI.', 'GMB': 'GAM.', 'GNB': 'G.-B.', 'LSO': 'LES.', 'SWZ': 'ESW.', 'SLV': 'EL SAL.',
        'CRI': 'C.R.', 'GTM': 'GUAT.', 'HND': 'HOND.', 'NIC': 'NIC.', 'PAN': 'PAN.', 'BLZ': 'BEL.',
        'TGO': 'TOGO', 'BEN': 'BENIN', 'GNQ': 'EQ. G.', 'SLE': 'S.L.', 'LBR': 'LIB.',
        'BTN': 'BHU.', 'TWN': 'TAIW.', 'TTO': 'T. & T.', 'DOM': 'DOM. REP.', 'QAT': 'QATAR',
        'KOR': 'S. KOREA'}

# The 15 largest countries get the big spaced capitals.
MAJOR = ['RUS', 'CAN', 'USA', 'CHN', 'BRA', 'AUS', 'IND', 'KAZ', 'ARG', 'DZA', 'COD',
         'SAU', 'MEX', 'GRL', 'LBY']
PREFERRED = {'USA': (-98.5, 36.9)}            # preferred label anchor (lon, lat)
# Island nations whose names read best in a chosen patch of open water.
FIXED_WATER = {'GBR': ('UNITED\nKINGDOM', [(-10.7, 59.1), (-11.4, 58.5), (-13.2, 57.4), (-13.8, 58.6), (-12.8, 56.2)]),
               'BHS': ('THE BAHAMAS', [(-71.2, 26.9), (-70.6, 25.8), (-71.8, 27.9), (-70.0, 24.8)])}

# Territories and specks that need no printed name on a travel map ...
_SPECKS = {'ATC', 'IOA', 'IOT', 'ATF', 'HMD', 'KAS', 'CYN', 'SGS', 'PCN', 'NFK', 'WLF', 'NIU',
           'NRU', 'TUV', 'MHL', 'FSM', 'PLW', 'KIR', 'ALD', 'GGY', 'JEY', 'IMN', 'SPM', 'BLM',
           'MAF', 'SXM', 'MSR', 'AIA', 'VAT', 'SMR', 'MCO', 'LIE', 'AND', 'HKG', 'MAC', 'SHN',
           'ASM', 'MNP', 'GUM', 'COK', 'PYF', 'NCL', 'FRO', 'VGB', 'VIR', 'CUW', 'ABW', 'BMU',
           'CYM', 'TCA', 'KNA', 'DMA', 'VCT', 'GRD', 'ATG', 'BRB', 'LCA', 'SYC', 'COM', 'MUS',
           'STP', 'CPV', 'MDV', 'TON', 'WSM', 'BHR', 'SOL', 'PSX', 'ATA', 'FLK'}
# ... except islands that are travel destinations in their own right.
KEEP_ISLANDS = {'BHS', 'CUB', 'JAM', 'PRI', 'ABW', 'CUW', 'BRB', 'LCA', 'CYM', 'TCA', 'BMU',
                'MDV', 'MUS', 'SYC', 'PYF', 'FJI', 'MLT', 'CYP', 'SGP', 'ISL'}
SKIP = _SPECKS - KEEP_ISLANDS

OCEANS = [  # spaced text, candidate (lon, lat) positions in open water
    ('N O R T H   P A C I F I C\nO C E A N', [(-142, 32), (-150, 28), (-135, 38)]),
    ('N O R T H   A T L A N T I C\nO C E A N', [(-42, 34), (-45, 30), (-40, 38)]),
    ('S O U T H   A T L A N T I C\nO C E A N', [(-16, -27), (-20, -30), (-12, -22)]),
    ('S O U T H   P A C I F I C\nO C E A N', [(-108, -30), (-112, -36), (-104, -24), (-118, -40)]),
    ('I N D I A N\nO C E A N', [(78, -27), (75, -22), (82, -32)]),
    ('S O U T H E R N\nO C E A N', [(100, -55), (115, -55), (85, -56)]),
    ('A R C T I C\nO C E A N', [(-150, 77.5), (-145, 76)]),
    ('A R C T I C\nO C E A N', [(162, 79), (150, 79), (170, 78)]),
]
SEAS = [  # name, lon, lat, rotation
    ('Caribbean Sea', -70.5, 14.2, 0), ('Gulf of Mexico', -90, 25.3, 0),
    ('Mediterranean Sea', 18.5, 34.2, 0), ('Arabian Sea', 64, 14, 0),
    ('Bay of Bengal', 88.5, 14.5, 0), ('South China Sea', 114, 13.5, 0),
    ('Philippine Sea', 133, 20, 0), ('Sea of Japan', 134.5, 40.5, 40),
    ('East China Sea', 126, 29, 0), ('Coral Sea', 156, -16, 0), ('Tasman Sea', 161, -38, 0),
    ('Red Sea', 38.3, 20.6, -58), ('Black Sea', 34.5, 43.3, 0), ('North Sea', 3.4, 56.3, 0),
    ('Baltic Sea', 19.2, 56.8, 60), ('Norwegian Sea', 2, 67.5, 0), ('Barents Sea', 41, 73.5, 0),
    ('Kara Sea', 70, 75.5, 0), ('Greenland Sea', -6, 76, 0), ('Labrador Sea', -54, 58.5, 0),
    ('Hudson Bay', -86, 60, 0), ('Gulf of Alaska', -146, 56.5, 0), ('Bering Sea', 178, 58, 0),
    ('Beaufort Sea', -140, 72.3, 0), ('Baffin Bay', -66, 73.5, 0), ('Sea of Okhotsk', 149, 55, 0),
    ('Gulf of Guinea', 2.5, 1.5, 0),
    ('Great Australian Bight', 130, -36.2, 0), ('Timor Sea', 126, -11.5, 0),
    ('Drake Passage', -64, -59.5, 0), ('Scotia Sea', -42, -58, 0),
    ('Weddell Sea', -40, -68, 0), ('Caspian Sea', 50.6, 42, -65), ('Persian Gulf', 51.5, 27.0, -35),
    ('Bay of Biscay', -5.2, 45.2, 0), ('Gulf of California', -110.6, 26.5, -50),
]
SEA_ALTERNATES = {
    'Mediterranean Sea': [(5.5, 38.6), (30.0, 33.6), (17.5, 33.2)], 'Black Sea': [(33.0, 42.6), (36.0, 44.0)],
    'Red Sea': [(37.5, 21.5), (39.5, 18.5)], 'South China Sea': [(113, 11), (115, 16), (112, 8)],
    'East China Sea': [(125, 28), (127, 30.5)], 'Sea of Japan': [(135.5, 41.5), (133, 38.8)],
    'North Sea': [(2.5, 57.5), (4.0, 55.2)], 'Baltic Sea': [(19.5, 57.5), (20, 55.8)],
    'Timor Sea': [(125, -12.5), (128, -11.8)], 'Caspian Sea': [(50.5, 43.5), (51, 40.5)],
    'Persian Gulf': [(51.0, 27.4), (52.5, 26.3)], 'Caribbean Sea': [(-68, 14.5), (-73, 13.2)],
    'Gulf of Mexico': [(-91, 25.5), (-88, 24.5)], 'Coral Sea': [(155, -14), (158, -20)],
}

# Subdivision codes where Natural Earth's postal field is missing or not the usual one.
SUBDIVISION_ABBR = {
    'Western Australia': 'WA', 'Northern Territory': 'NT', 'South Australia': 'SA', 'Queensland': 'QLD',
    'Tasmania': 'TAS', 'Victoria': 'VIC', 'New South Wales': 'NSW',
    'Newfoundland and Labrador': 'NL', 'Prince Edward Island': 'PE', 'Nova Scotia': 'NS',
    'New Brunswick': 'NB', 'Quebec': 'QC', 'Québec': 'QC', 'Ontario': 'ON', 'Manitoba': 'MB',
    'Saskatchewan': 'SK', 'Alberta': 'AB', 'British Columbia': 'BC', 'Yukon': 'YT',
    'Northwest Territories': 'NT', 'Nunavut': 'NU',
}
SUBDIVISION_SKIP = {'District of Columbia', 'Jervis Bay Territory', 'Australian Capital Territory'}

# Popular travel destinations, most popular first. When two are closer than the pin
# spacing, the earlier one wins.
TRAVEL = [
    ('Paris', 2.352, 48.857), ('London', -0.128, 51.507), ('Rome', 12.496, 41.903),
    ('Tokyo', 139.692, 35.690), ('Barcelona', 2.173, 41.385), ('Istanbul', 28.978, 41.008),
    ('Bangkok', 100.502, 13.756), ('Dubai', 55.271, 25.205), ('Los Angeles', -118.244, 34.052),
    ('Sydney', 151.209, -33.868), ('Rio de Janeiro', -43.173, -22.907), ('Cancún', -86.851, 21.161),
    ('Las Vegas', -115.140, 36.170), ('Venice', 12.316, 45.441), ('Florence', 11.256, 43.770),
    ('Prague', 14.438, 50.076), ('Lisbon', -9.139, 38.722), ('Santorini', 25.432, 36.393),
    ('Bali', 115.189, -8.409), ('Kyoto', 135.768, 35.012), ('Seoul', 126.978, 37.566),
    ('Hong Kong', 114.169, 22.319), ('Singapore', 103.820, 1.352), ('Cape Town', 18.424, -33.925),
    ('Marrakesh', -7.981, 31.630), ('Cairo', 31.236, 30.044), ('Honolulu', -157.858, 21.307),
    ('Vienna', 16.373, 48.208), ('Madrid', -3.704, 40.417), ('Athens', 23.728, 37.984),
    ('Dublin', -6.260, 53.350), ('Edinburgh', -3.188, 55.953), ('Copenhagen', 12.568, 55.676),
    ('Reykjavík', -21.940, 64.147), ('Budapest', 19.040, 47.498), ('Berlin', 13.405, 52.520),
    ('Vancouver', -123.121, 49.283), ('Toronto', -79.383, 43.653), ('Montréal', -73.568, 45.502),
    ('Boston', -71.059, 42.360), ('Seattle', -122.332, 47.606), ('New Orleans', -90.072, 29.951),
    ('Nashville', -86.781, 36.163), ('Denver', -104.990, 39.739), ('Mexico City', -99.133, 19.433),
    ('Machu Picchu', -72.545, -13.163), ('Buenos Aires', -58.382, -34.604), ('Lima', -77.043, -12.046),
    ('Cartagena', -75.479, 10.391), ('Havana', -82.366, 23.113), ('San Juan', -66.106, 18.466),
    ('Punta Cana', -68.405, 18.582), ('Cabo San Lucas', -109.912, 22.890),
    ('Banff', -115.572, 51.178), ('Québec City', -71.208, 46.813), ('Anchorage', -149.900, 61.218),
    ('Nice', 7.262, 43.710), ('Amalfi', 14.603, 40.634), ('Milan', 9.190, 45.464),
    ('Zurich', 8.541, 47.377), ('Munich', 11.582, 48.135), ('Stockholm', 18.069, 59.329),
    ('Oslo', 10.752, 59.914), ('Helsinki', 24.938, 60.170), ('Seville', -5.984, 37.389),
    ('Porto', -8.611, 41.150), ('Dubrovnik', 18.094, 42.651), ('Kraków', 19.945, 50.065),
    ('Moscow', 37.618, 55.756), ('St Petersburg', 30.336, 59.934), ('Jerusalem', 35.214, 31.769),
    ('Petra', 35.444, 30.329), ('Nairobi', 36.822, -1.292), ('Zanzibar', 39.197, -6.165),
    ('Victoria Falls', 25.857, -17.925), ('Johannesburg', 28.047, -26.204),
    ('Shanghai', 121.474, 31.230), ('Beijing', 116.407, 39.904), ('Taipei', 121.565, 25.033),
    ('Phuket', 98.388, 7.880), ('Chiang Mai', 98.993, 18.788), ('Hanoi', 105.834, 21.028),
    ('Ho Chi Minh City', 106.630, 10.823), ('Siem Reap', 103.860, 13.362),
    ('Kuala Lumpur', 101.687, 3.139), ('Manila', 120.984, 14.600), ('Delhi', 77.209, 28.614),
    ('Jaipur', 75.787, 26.912), ('Mumbai', 72.878, 19.076), ('Ahmedabad', 72.571, 23.023),
    ('Goa', 73.828, 15.300), ('Kochi', 76.267, 9.931), ('Kathmandu', 85.324, 27.717),
    ('Melbourne', 144.963, -37.814), ('Cairns', 145.771, -16.920), ('Perth', 115.861, -31.950),
    ('Gold Coast', 153.400, -28.017), ('Auckland', 174.763, -36.848),
    ('Queenstown', 168.663, -45.031), ('Bora Bora', -151.741, -16.500), ('Hiroshima', 132.455, 34.385),
    ('Santiago', -70.669, -33.449), ('Quito', -78.468, -0.180), ('San José', -84.091, 9.928),
    ('Tulum', -87.465, 20.211), ('Fez', -5.008, 34.018), ('Mykonos', 25.329, 37.446),
    ('Split', 16.440, 43.508), ('Bruges', 3.225, 51.209), ('Salzburg', 13.055, 47.809),
    ('Lake Como', 9.257, 45.987),
]
