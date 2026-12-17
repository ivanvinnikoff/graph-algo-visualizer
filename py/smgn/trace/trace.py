"""Trace: послідовність знімків і файл траси JSON (ARCHITECTURE §4.3).

Етап 3: зберігаються лише повні знімки (keyframe_every=1). Інтерфейс materialize(i)
той самий, що й для keyframe+patch (§4.2), тож patch-і додаються без змін у споживачах.
"""
import copy, json

FORMAT, VERSION = "smgn-trace", 1


class Trace:
    def __init__(self, algorithm, input, params, steps, choices=(), groups=(), result=None,
                 warnings=(), pending_choice=None):
        self.algorithm, self.input, self.params = algorithm, input, params
        self.steps = list(steps)
        self.choices, self.groups = list(choices), list(groups)
        self.result, self.warnings, self.pending_choice = result, list(warnings), pending_choice

    def __len__(self):
        return len(self.steps)

    def materialize(self, i):
        """Повний логічний знімок кроку i (§4.4)."""
        return copy.deepcopy(self.steps[i])

    def frames(self):
        return [s for s in self.steps if s["level"] == "frame"]

    def to_dict(self):
        return {"format": FORMAT, "version": VERSION, "algorithm": self.algorithm,
                "input": self.input, "params": self.params, "choices": self.choices,
                "groups": self.groups, "keyframe_every": 1, "steps": self.steps,
                "result": self.result, "pending_choice": self.pending_choice,
                "warnings": self.warnings}

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":"))

    @staticmethod
    def from_dict(d):
        if d.get("format") != FORMAT:
            raise ValueError("це не файл траси smgn-trace")
        return Trace(d["algorithm"], d["input"], d["params"], d["steps"], d.get("choices", ()),
                     d.get("groups", ()), d.get("result"), d.get("warnings", ()), d.get("pending_choice"))
