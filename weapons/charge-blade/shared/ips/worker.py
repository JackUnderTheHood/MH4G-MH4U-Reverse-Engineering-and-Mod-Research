"""Run the original regional sources in separate interpreters.

The EUR port rebinds the USA relocation globals at import time. Never import
both packagers into a long-running tool that also serves another region.
"""
from pathlib import Path
import sys


def run(region: str, stage: Path) -> None:
    here = Path(__file__).resolve().parent
    cb = here.parents[1]
    sys.path[:0] = [str(here), str(cb / "fast-morph-gp/src/ips"),
                    str(cb / "charged-double-slash-gp/src/ips")]
    import gp_workspace
    gp_workspace.use_new_directory(stage)
    if region == "jpn":
        import build_fast_morph_gp_burst_layeredfs_v4 as fast
        import build_mh4g_v4_double_charge_slash_gp_v1 as combined
        fast.main()
        combined.main()
    elif region == "usa":
        import build_mh4u_usa_v11_native_gp_release_candidates as usa
        usa.main()
    elif region == "eur":
        import build_mh4u_eur_v11_native_gp_releases as europe
        europe.main()
    else:
        raise ValueError("Choose jpn, usa or eur")


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]).resolve())
