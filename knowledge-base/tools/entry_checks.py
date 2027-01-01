"""Find and verify additional stock entries from executable paths and controlled replays."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import native_index as ni
from native_index import ROOT, STRUCTURE, require, records
from stock_flow import REGIONS, BASE, TEXT_END
from actor_probes import load_word, jump

LEDGER = ROOT/"regional/experiments.tsv"


def recover(images,probes):
    """Find an exact A32 span except for relocated direct calls. Reject zero or multiple matches."""
    jp = images["jpn"]
    starts = {reg:{} for reg in REGIONS}
    seeds = {int(r[0][4:]):int(r[2],16) for r in ni.lines(STRUCTURE,"inventory") if int(r[0][4:]) in probes}
    for idx,(offset,size) in probes.items():
        cursor = seeds[idx]+offset
        spans = []
        first = 0
        for i in range(0,size,4):
            value = load_word(jp,cursor+i)
            if (value>>24)&15==11:
                if first<i:
                    spans.append((first,jp[cursor-BASE+first:cursor-BASE+i]))
                first = i+4
        if first<size:
            spans.append((first,jp[cursor-BASE+first:cursor-BASE+size]))
        shift,needle = max(spans,key=lambda pair:len(pair[1]))
        require(len(needle)>=16 and size%4==0 and offset%4==0,"Weak entry probe")
        for reg,limit in zip(REGIONS,TEXT_END):
            im = images[reg]
            found = set()
            at = im.find(needle,shift,limit-BASE)
            while at>=0:
                p = at-shift
                if p>=offset and p%4==0 and p+size<=limit-BASE and all(im[p+k:p+k+len(b)]==b for k,b in spans):
                    found.add(BASE+p-offset)
                at = im.find(needle,at+1,limit-BASE)
            require(len(found)==1 and (reg!="jpn" or seeds[idx] in found),
                    f"{reg} gave {len(found)} candidates for {idx}")
            starts[reg][idx] = found.pop()
    return starts


def targets(img,local,links):
    for caller,offset,callee in links:
        dest = jump(img,local[caller]+offset)
        require(local.setdefault(callee,dest)==dest,
                f"Disagreeing target between {caller} and {callee} at +{offset:X}")


def families():
    import equipment_probes
    import quest_probes
    import motion_probes
    import monster_probes
    import selection_probes
    import scoring_probes
    import descriptor_probes
    import ecology_probes
    import vitality_probes
    import family_probes
    import exit_probes
    import placement_probes
    import main_probes
    import notes_probes
    import geometry_probes
    import roster_probes
    import hitzone_probes
    import resolver_probes
    import status_probes
    import setup_probes
    import push_probes
    import siege_probes
    import effect_probes
    import binding_probes
    import owner_probes
    import generator_probes
    import mount_probes
    import dependency_probes
    import pose_probes
    import seal_probes
    import property_probes
    import stereo_probes
    import frustum_probes
    import quad_probes
    import filter_probes
    import glyph_probes
    import letter_probes
    import draw_probes
    import matrix_probes
    import combiner_probes
    import keyboard_probes
    import recipe_probes
    import control_probes
    import reward_probes
    import movement_probes
    import latch_probes
    import sound_probes
    import voice_probes
    import apparel_probes
    import honing_probes
    import inventory_probes
    import partners_probes
    import lifecycle_probes
    import decisions_probes
    import routing_probes
    import sensing_probes
    import birth_probes
    import signals_probes
    import aftermath_probes
    import lexicon_probes
    import notebook_probes
    import typeset_probes
    import hudpool_probes
    import panel_probes
    import timeline_probes
    import curves_probes
    import coordinates_probes
    import preview_probes
    import eligibility_probes
    import registry_probes
    import packets_probes
    import upload_probes
    import textures_probes
    import basis_probes
    import keyframes_probes
    import particles_probes
    import tints_probes
    import lighting_probes
    import cadence_probes
    import envelopes_probes
    import ordnance_probes
    import bursts_probes
    import discharge_probes
    import palico_probes
    import companions_probes
    import root_motion_probes
    import buttons_probes
    import battle_hud_probes
    import weapon_hud_probes
    import ammo_hud_probes
    import item_grid_probes
    import wystone_init_probes
    import actor_audio_probes
    import audio_publish_probes
    import cue_events_probes
    import sharpness_hud_probes
    import field_checks_probes
    import tool_awards_probes
    import frame_dispatch_probes
    import item_bar_probes
    return {"equipment":equipment_probes.survey,"quest":quest_probes.survey,"motion":motion_probes.survey,"monster":monster_probes.survey,"selection":selection_probes.survey,"scoring":scoring_probes.survey,"descriptor":descriptor_probes.survey,"ecology":ecology_probes.survey,"vitality":vitality_probes.survey,"family":family_probes.survey,"exit":exit_probes.survey,"placement":placement_probes.survey,"main":main_probes.survey,"notes":notes_probes.survey,"geometry":geometry_probes.survey,"roster":roster_probes.survey,"hitzone":hitzone_probes.survey,"resolver":resolver_probes.survey,"status":status_probes.survey,"setup":setup_probes.survey,"push":push_probes.survey,"siege":siege_probes.survey,"effect":effect_probes.survey,"binding":binding_probes.survey,"owner":owner_probes.survey,"generator":generator_probes.survey,"mount":mount_probes.survey,"dependency":dependency_probes.survey,"pose":pose_probes.survey,"seal":seal_probes.survey,"property":property_probes.survey,"stereo":stereo_probes.survey,"frustum":frustum_probes.survey,"quad":quad_probes.survey,"filter":filter_probes.survey,"glyph":glyph_probes.survey,"letter":letter_probes.survey,"draw":draw_probes.survey,"matrix":matrix_probes.survey,"combiner":combiner_probes.survey,"keyboard":keyboard_probes.survey,"recipe":recipe_probes.survey,"control":control_probes.survey,"reward":reward_probes.survey,"movement":movement_probes.survey,"latch":latch_probes.survey,"sound":sound_probes.survey,"voice":voice_probes.survey,"apparel":apparel_probes.survey,"honing":honing_probes.survey,"inventory":inventory_probes.survey,"partners":partners_probes.survey,"lifecycle":lifecycle_probes.survey,"decisions":decisions_probes.survey,"routing":routing_probes.survey,"sensing":sensing_probes.survey,"birth":birth_probes.survey,"signals":signals_probes.survey,"aftermath":aftermath_probes.survey,"lexicon":lexicon_probes.survey,"notebook":notebook_probes.survey,"typeset":typeset_probes.survey,"hudpool":hudpool_probes.survey,"panel":panel_probes.survey,"timeline":timeline_probes.survey,"curves":curves_probes.survey,"coordinates":coordinates_probes.survey,"preview":preview_probes.survey,"eligibility":eligibility_probes.survey,"registry":registry_probes.survey,"packets":packets_probes.survey,"upload":upload_probes.survey,"textures":textures_probes.survey,"basis":basis_probes.survey,"keyframes":keyframes_probes.survey,"particles":particles_probes.survey,"tints":tints_probes.survey,"lighting":lighting_probes.survey,"cadence":cadence_probes.survey,"envelopes":envelopes_probes.survey,"ordnance":ordnance_probes.survey,"bursts":bursts_probes.survey,"discharge":discharge_probes.survey,"palico":palico_probes.survey,"companions":companions_probes.survey,"root_motion":root_motion_probes.survey,"buttons":buttons_probes.survey,"battle_hud":battle_hud_probes.survey,"weapon_hud":weapon_hud_probes.survey,"ammo_hud":ammo_hud_probes.survey,"item_grid":item_grid_probes.survey,"wystone_init":wystone_init_probes.survey,"actor_audio":actor_audio_probes.survey,"audio_publish":audio_publish_probes.survey,"cue_events":cue_events_probes.survey,"sharpness_hud":sharpness_hud_probes.survey,"field_checks":field_checks_probes.survey,"tool_awards":tool_awards_probes.survey,"frame_dispatch":frame_dispatch_probes.survey,"item_bar":item_bar_probes.survey}


def run(images):
    output = {}
    for test,probe in families().items():
        for i,values in probe(images).items():
            require(i not in output,"Entry has two test owners")
            output[i] = (*values,test)
    return output


def proposals(images=None):
    data = {}
    for row in records(LEDGER):
        i = ni.parse_id(row["native_id"])
        require(i not in data and row["case"] in families(),"Invalid probe group")
        data[i] = (*(int(row[k],16) for k in REGIONS),int(row["per_region"]),row["case"])
    if images is not None:
        actual = run(images)
        require(actual==data,"Independent path recovery or launch count changed")
        data = actual
    selected = {i:int(r[2],16) for i,r in enumerate(ni.lines(STRUCTURE,"inventory"),1) if i in data}
    require(data and len(data)==len(selected) and all(selected[i]==v[0] and v[3]>0 for i,v in data.items()),
            "Missing experiment")
    for col,limit in enumerate(TEXT_END):
        addresses = {r[col] for r in data.values()}
        require(len(addresses)==len(data) and all(BASE<=a<limit and a%4==0 for a in addresses),
                "Ambiguous experiment")
    return {jp:((jp,us,eu),"experiment") for jp,us,eu,count,group in data.values()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,help="Reproduce the tests in the three private programs")
    a = p.parse_args()
    if a.config:
        from verify_ports import images
        found = proposals(images(a.config))
    else:
        found = proposals()
    print(json.dumps(dict(entries=len(found),replayed=bool(a.config),
                          per_region=sum(int(r["per_region"]) for r in records(LEDGER)))))


if __name__ == "__main__":
    main()
