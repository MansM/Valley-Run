"""Runs inside Unreal: brings game/export/sound into the project"""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal as U; from ue_import import EA, log, task, EXP
S = os.path.join(EXP, 'sound'); I = json.load(open(os.path.join(S, 'sound.json')))
for n, q in I.items():
    task([os.path.join(S, n+'.wav')], '/Game/Sound'); w = EA.load_asset('/Game/Sound/'+n); w.set_editor_property('looping', q['loop']); EA.save_loaded_asset(w); log(n, w.get_editor_property('duration'), 'loop' if q['loop'] else '')
