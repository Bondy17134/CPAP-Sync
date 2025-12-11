import logging


class BranchMapper:
    def map_branch_to_warehouse(branch):
        branch_map = {
            "SADE": "ADELASTORE",
            "VBAL": "BALLASTORE",
            "VBEN": "BENDISTORE",
            "QBIL": "BILOESTORE",
            "ACAN": "CANBESTORE",
            "QCHE": "CHERMSTORE",
            "HEAD": "DC BUNDALL",
            "ONLI": "DC BUNDALL",
            "DVET": "DVA MOBILE",
            "QGLA": "GLADSSTORE",
            "QGOL": "GOLDCSTORE",
            "NGOS": "GOSFOSTORE",
            "QIPS": "IPSWISTORE",
            "QMAC": "MACKASTORE",
            "QMAR": "MAROOSTORE",
            "QMBH": "MARYBSTORE",
            "NMAS": "MASCOSTORE",
            "QMOR": "MORAYSTORE",
            "QMTG": "MTGRASTORE",
            "NPEN": "PENRISTORE",
            "QSAN": "SANDSSTORE",
            "QTOO": "TOOWOSTORE",
            "QTOW": "TOWNSSTORE",
            "QTWG": "WESLYSTORE",
            "QCAI": "CAIRNSTORE",
            "VGEE": "GEELOSTORE",
            "QHER": "HERVESTORE",
            "ASTA": "DC BUNDALL",
            "NWOL": "WOLLOSTORE"
        }
        try:
            return branch_map[branch]
        except KeyError:
            logging.error(f"Branch {branch} not found in branch map!")
            return None