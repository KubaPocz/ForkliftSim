"""Usuwa wszystkie aktory z aktualnie otwartego levelu, zostawiając oświetlenie,
niebo, atmosferę, mgłę, post-process i ustawienia świata.

Uruchom w Unreal Editor: Output Log -> pole na dole przełącz na "Cmd" i wpisz:
    py "K:/GitHub/ForkliftSim/ForkliftSim/Content/Python/clear_level.py"
Potem Ctrl+S, żeby zapisać mapę. Ctrl+Z cofa usunięcie.
"""
import unreal

KEEP_CLASSES = (
    unreal.Light,                      # DirectionalLight, PointLight, SpotLight, RectLight
    unreal.SkyLight,
    unreal.SkyAtmosphere,
    unreal.ExponentialHeightFog,
    unreal.VolumetricCloud,
    unreal.PostProcessVolume,
    unreal.WorldSettings,
    unreal.Brush,                      # domyślny brush levelu
    unreal.LightmassImportanceVolume,
)
# Aktory bez dedykowanej klasy w Pythonie (np. BP_Sky_Sphere) – po nazwie klasy
KEEP_NAME_HINTS = ("Sky", "Atmosphere", "Fog", "Cloud", "Light", "PostProcess",
                   "WorldDataLayers", "WorldPartitionMiniMap", "AbstractNavData")

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
to_delete, kept = [], []
for actor in actor_sub.get_all_level_actors():
    cls_name = actor.get_class().get_name()
    if isinstance(actor, KEEP_CLASSES) or any(h in cls_name for h in KEEP_NAME_HINTS):
        kept.append(f"{actor.get_actor_label()} ({cls_name})")
    else:
        to_delete.append(actor)

with unreal.ScopedEditorTransaction("Clear level (keep lighting)"):
    for actor in to_delete:
        actor_sub.destroy_actor(actor)

unreal.log(f"[clear_level] Usunieto {len(to_delete)} aktorow. Zostawiono {len(kept)}:")
for k in kept:
    unreal.log(f"  - {k}")
