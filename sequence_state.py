from enum import Enum

class SequenceState(Enum):
    IDLE            = "IDLE"
    OPEN            = "OPEN"
    RECOVER_PENDING = "RECOVER_PENDING"
    RECOVER_OPEN    = "RECOVER_OPEN"
    CLOSED          = "CLOSED"

class SequenceResult(Enum):
    WIN_CLEAN        = "WIN_CLEAN"
    WIN_WITH_RECOVER = "WIN_WITH_RECOVER"
    LOSS_RECOVERED   = "LOSS_RECOVERED"
    LOSS_FULL        = "LOSS_FULL"

class Sequence:
    def __init__(self, cycle_id, setup_mode, pips):
        self.cycle_id       = cycle_id
        self.setup_mode     = setup_mode
        self.pips           = pips
        self.state          = SequenceState.IDLE
        self.result         = None
        self.jambe_buy      = None
        self.jambe_sell     = None
        self.recover        = None
        self.recover_ouvert = False
        self.recover_done   = False
        self.jambe_gagnante = None
        self.jambe_perdante = None

    def ouvrir(self, jambe_buy, jambe_sell):
        self.jambe_buy  = jambe_buy
        self.jambe_sell = jambe_sell
        self.state      = SequenceState.OPEN

    def sl_touche(self, direction_perdante):
        self.jambe_perdante = direction_perdante
        self.jambe_gagnante = "SELL" if direction_perdante == "BUY" else "BUY"
        self.state = SequenceState.RECOVER_PENDING

    def ouvrir_recover(self, recover_info):
        if self.recover_done:
            return False
        self.recover        = recover_info
        self.recover_ouvert = True
        self.state          = SequenceState.RECOVER_OPEN
        return True

    def fermer_sequence(self, result):
        self.result       = result
        self.recover_done = True
        self.state        = SequenceState.CLOSED

    def to_dict(self):
        return {
            "cycle_id":       self.cycle_id,
            "setup_mode":     self.setup_mode,
            "pips":           self.pips,
            "state":          self.state.value,
            "result":         self.result.value if self.result else None,
            "jambe_gagnante": self.jambe_gagnante,
            "jambe_perdante": self.jambe_perdante,
            "jambe_buy":      self.jambe_buy,
            "jambe_sell":     self.jambe_sell,
            "recover":        self.recover,
        }