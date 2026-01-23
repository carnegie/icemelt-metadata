import os
import warnings

try:
    from obspy.clients.nrl import NRL

except ImportError:
    raise SystemExit('Error: This script requires ObsPy, which failed to import. Perhaps you meant to run this\n'
                     '       inside a conda environment that you forgot to activate, or such?')

nrl_home = os.getenv('NRL_HOME', False)
if not os.path.isdir(nrl_home):
    raise SystemExit('Error: This script requires access to a local copy of the Nominal Response Library (NRL).\n' 
                     '       The environment variable $NRL_HOME must point to a directory containing such copy.\n'
                     '       (See the NRL homepage https://ds.iris.edu/ds/nrl/ for download instructions;\n'
                     '       either RESP or StationXML version of the NRL should work.)')

nrl = NRL(nrl_home)

from obspy import read_inventory
from obspy.core.inventory.util import Equipment

from obspy.core.inventory import Inventory
from obspy.core.inventory import Network, Station, Channel, Site
from obspy.core.inventory import CoefficientsTypeResponseStage
from obspy.core.inventory import InstrumentSensitivity
from obspy.core.inventory import Response
from obspy import UTCDateTime


# By default this accesses the NRL online. Offline copies of the NRL can
# also be used instead
#nrl = NRL()
# The contents of the NRL can be explored interactively in a Python prompt,
# see API documentation of NRL submodule:
# http://docs.obspy.org/packages/obspy.clients.nrl.html
# Here we assume that the end point of data logger and sensor are already
# known:


# REF TEK RT72A-08 16-bit data logger configurations:
rt72a_10hz_hi = ['REFTEK', '72A08-16bit', '32', '16 bits', '10 Hz']
rt72a_10hz_lo = ['REFTEK', '72A08-16bit', '1', '16 bits', '10 Hz']
rt72a_50hz_hi = ['REFTEK', '72A08-16bit', '32', '16 bits', '50 Hz']

# Streckeisen STS-2 sensor (TODO: check generation):
sts2 = ['Streckeisen', 'STS-2', '1', '1500']

# Sensor/datalogger combinations:
resp_sts2_10hz_hi = nrl.get_response(sensor_keys=sts2, datalogger_keys=rt72a_10hz_hi)
resp_sts2_10hz_lo = nrl.get_response(sensor_keys=sts2, datalogger_keys=rt72a_10hz_lo)
resp_sts2_50hz_hi = nrl.get_response(sensor_keys=sts2, datalogger_keys=rt72a_50hz_hi)

# Instrument configurations

def sts_2(serial_number):
    return Equipment(
        type="seismometer",
        description="Streckeisen STS-2",
        manufacturer="Streckeisen",
        model="STS-2",
        serial_number=serial_number)

def rt72a(serial_number):
    return Equipment(
        type="data_logger",
        description="REF TEK RT72A-08",
        manufacturer="REF TEK",
        model="RT72A-08",
        serial_number=serial_number)

# 10Hz high-gain setup for continuous data

def append_10hz_hi_channels(sta, response, sensor, logger, start_date=None, end_date=None, location_code=""):
    def channel(code, azimuth, dip):
        return Channel(
            code=code,
            location_code=location_code,
            latitude=sta.latitude,
            longitude=sta.longitude,
            elevation=sta.elevation,
            depth=0.0,
            azimuth=azimuth,
            dip=dip,
            sample_rate=10,
            start_date=sta.start_date if start_date is None else start_date,
            end_date=sta.end_date if end_date is None else end_date,
            response=response,
            sensor=sensor,
            data_logger=logger)
    sta.channels.append(channel("MHN", 0.0, 0.0))
    sta.channels.append(channel("MHE", 90.0, 0.0))
    sta.channels.append(channel("MHZ", 0.0, -90.0))

def append_sts2_10hz_hi_channels(sta, sensor, logger, start_date=None, end_date=None, location_code=""):
    append_10hz_hi_channels(sta, resp_sts2_10hz_hi, ##
                          sts_2(sensor), rt72a(logger),
                          start_date, end_date, location_code)

# 50Hz high-gain setup for subsets of data.

def append_50hz_hi_channels(sta, response, sensor, logger, start_date=None, end_date=None, location_code=""):
    def channel(code, azimuth, dip):
        return Channel(
            code=code,
            location_code=location_code,
            latitude=sta.latitude,
            longitude=sta.longitude,
            elevation=sta.elevation,
            depth=0.0,
            azimuth=azimuth,
            dip=dip,
            sample_rate=50,
            start_date=sta.start_date if start_date is None else start_date,
            end_date=sta.end_date if end_date is None else end_date,
            response=response,
            sensor=sensor,
            data_logger=logger)
    sta.channels.append(channel("BHN", 0.0, 0.0))
    sta.channels.append(channel("BHE", 90.0, 0.0))
    sta.channels.append(channel("BHZ", 0.0, -90.0))

def append_sts2_50hz_hi_channels(sta, sensor, logger, start_date=None, end_date=None, location_code=""):
    append_50hz_hi_channels(sta, resp_sts2_50hz_hi, ##
                            sts_2(sensor), rt72a(logger),
                            start_date, end_date, location_code)

# TODO there should be also 10Hz low-gain data


# Helper functions
# TODO is the fix_dates step really necessary in this way?

def fix_dates(sta):
    sta.start_date = sta.creation_date
    sta.end_date = sta.termination_date
    return sta

def append_station(net, sta):
    sta.start_date = sta.creation_date
    sta.end_date = sta.termination_date
    net.stations.append(sta)

# Network setup

inv = Inventory(
    networks=[],
    source="Carnegie Institution for Science")

# ICEMELT network code XV:
# https://fdsn.org/networks/detail/XV_1993/

network_end=UTCDateTime(1996, 12, 31)

net = Network(
    code="XV",
    stations=[],
    description="ICEMELT",
    start_date=UTCDateTime(1994, 1, 1),
    end_date=network_end)

# -------------------------------------------------------------------------
# XV.AKUD
akud = fix_dates(Station(
    code="AKUD",
    latitude=65.6859,
    longitude=-18.0999,
    elevation=25.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Akureyri Digital")))
append_sts2_10hz_hi_channels(akud, "", "660")
append_sts2_50hz_hi_channels(akud, "", "660")
append_station(net, akud)

# XV.ASBS
asbs = fix_dates(Station(
    code="ASBS",
    latitude=65.7047,
    longitude=-14.9171,
    elevation=30.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Asbrandsstadir")))
append_sts2_10hz_hi_channels(asbs, "19132", "562")
append_station(net, asbs)

# XV.ASKJ
askj = fix_dates(Station(
    code="ASKJ",
    latitude=64.9844,
    longitude=-16.6754,
    elevation=720.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Askja")))
append_sts2_10hz_hi_channels(askj, "", "460")
append_station(net, askj)

# XV.BIRH
birh = fix_dates(Station(
    code="BIRH",
    latitude=65.0073,
    longitude=-14.6189,
    elevation=150.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Birkihlid")))
append_sts2_10hz_hi_channels(birh, "19131", "561")
append_station(net, birh)

# XV.BLOL
blol = fix_dates(Station(
    code="BLOL",
    latitude=65.231,
    longitude=-19.7178,
    elevation=490.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Blondulon")))
append_sts2_10hz_hi_channels(blol, "29415", "660")
append_sts2_50hz_hi_channels(blol, "29415", "660")
append_station(net, blol)

# XV.BRE
bre = fix_dates(Station(
    code="BRE",
    latitude=66.2896,
    longitude=-16.4253,
    elevation=10.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Brekka, Melrakkaslettu")))
append_sts2_10hz_hi_channels(bre, "", "601")
append_station(net, bre)

# XV.HNJO
hnjo = fix_dates(Station(
    code="HNJO",
    latitude=65.5626,
    longitude=-24.1531,
    elevation=15.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Hnjotur")))
append_sts2_10hz_hi_channels(hnjo, "19042", "179")
append_station(net, hnjo)

# XV.HOFF
hoff = fix_dates(Station(
    code="HOFF",
    latitude=64.3967,
    longitude=-15.3404,
    elevation=50.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Hoffell")))
append_sts2_10hz_hi_channels(hoff, "19130", "535")
append_station(net, hoff)

# XV.HRAU
hrau = fix_dates(Station(
    code="HRAU",
    latitude=66.1186,
    longitude=-20.0987,
    elevation=10.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Hraun")))
append_sts2_10hz_hi_channels(hrau, "", "561")
append_station(net, hrau)

# XV.KAF
kaf = fix_dates(Station(
    code="KAF",
    latitude=63.9465,
    longitude=-17.6862,
    elevation=50.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Kalfafell, Fljotshverfi")))
append_sts2_10hz_hi_channels(kaf, "", "602")
append_station(net, kaf)

# XV.KLU
klu = fix_dates(Station(
    code="KLU",
    latitude=65.7817,
    longitude=-21.5177,
    elevation=10.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Kluka, Bjarnarfirdi, Strondum")))
append_sts2_10hz_hi_channels(klu, "", "600")
append_station(net, klu)

# XV.LJOP
ljop = fix_dates(Station(
    code="LJOP",
    latitude=64.0249,
    longitude=-19.0201,
    elevation=580.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Ljotipollur")))
append_sts2_10hz_hi_channels(ljop, "", "560")
append_station(net, ljop)

# XV.MDAL
mdal = fix_dates(Station(
    code="MDAL",
    latitude=66.1237,
    longitude=-23.2609,
    elevation=30.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Middalur")))
append_sts2_10hz_hi_channels(mdal, "69221", "178")
append_station(net, mdal)

# XV.NYD
nyd = fix_dates(Station(
    code="NYD",
    latitude=64.7345,
    longitude=-18.0688,
    elevation=800.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Nyidalur")))
append_sts2_10hz_hi_channels(nyd, "", "661")
append_station(net, nyd)

# XV.REYV
reyv = fix_dates(Station(
    code="REYV",
    latitude=64.1271,
    longitude=-21.9040,
    elevation=50.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Reykjavik")))
append_sts2_10hz_hi_channels(reyv, "69223", "155")
append_station(net, reyv)

# XV.SKOT
skot = fix_dates(Station(
    code="SKOT",
    latitude=65.3412,
    longitude=-17.2467,
    elevation=405.0,
    creation_date=UTCDateTime(1994, 1, 1, 0), # FIXME bogus
    termination_date=network_end,
    site=Site(name="Svartarkot")))
append_sts2_10hz_hi_channels(skot, "19029", "173")
append_sts2_50hz_hi_channels(skot, "19029", "173")
append_station(net, skot)

# Finish up ObsPy inventory data structure

inv.networks.append(net)

# Setup output directory

OUTPUT_DIR = "output"
os.mkdir(OUTPUT_DIR)

# Write metadata to a StationXML file. We also force a validation against
# the StationXML schema to ensure it produces a valid StationXML file.
#
# Note that it is also possible to serialize to any of the other inventory
# output formats ObsPy supports.
filename = f"{OUTPUT_DIR}/icemelt.station.xml"
inv.write(filename, format="stationxml", validate=True)

filename = f"{OUTPUT_DIR}/icemelt.station.kml"
inv.write(filename, format="kml")

# ---------------------
# From here onwards:
# Produce SAC-PZ files for local use

def polezero_f_mod(network, station, channel, sac_pz):
    return f"""* **********************************
* NETWORK   (KNETWK): {network}
* STATION    (KSTNM): {station}
* LOCATION   (KHOLE): 
* CHANNEL   (KCMPNM): {channel}
* **********************************
{sac_pz}"""

for network in inv:
    for station in network:
        for channel in station:
            selected_inv = inv.select(network=network.code, station=station.code, channel=channel.code)
            filename = f"{OUTPUT_DIR}/{network.code}.{station.code}..{channel.code}.pz"

            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                selected_inv.write(filename, format="sacpz")
