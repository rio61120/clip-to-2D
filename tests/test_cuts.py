from clip2d.cuts import cut_frames, scene_changes
from media import colors, ff


def test_hard_cut_found_within_one_frame(tmp_path):
    clip = colors(tmp_path / "c.mp4", [("red", 2.0), ("blue", 2.0)])
    cuts = cut_frames(*scene_changes(clip), fps=30)
    assert len(cuts) == 1 and abs(cuts[0] - 60) <= 1


def test_dissolve_counts_as_one_cut(tmp_path):
    a, b = colors(tmp_path / "a.mp4", [("red", 2.2)]), colors(tmp_path / "b.mp4", [("blue", 2.2)])
    out = tmp_path / "x.mp4"
    ff("-i", str(a), "-i", str(b), "-filter_complex", "xfade=transition=fade:duration=0.4:offset=1.8",
       "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(out))
    cuts = cut_frames(*scene_changes(out), fps=30)
    assert len(cuts) == 1 and abs(cuts[0] - 60) <= 6


def test_fast_pan_not_double_cut():
    assert cut_frames([(1.0, 0.3), (1.3, 0.4)], [], fps=30) == [39]


def test_weak_scores_ignored():
    assert cut_frames([(1.0, 0.12)], [(2.0, 0.149)], fps=30) == []


def test_fast_zoom_is_not_a_cut(tmp_path):
    out = tmp_path / "zoom.mp4"
    ff("-f", "lavfi", "-i", "testsrc2=s=360x640:r=30:d=3", "-vf",
       "zoompan=z='1+2*min(on/30\\,0.6)':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s=360x640:fps=30", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(out))
    sampled, every = scene_changes(out)
    assert max((s for _, s in sampled), default=0) >= 0.15, "the zoom must score like a cut for this test to mean anything"
    assert cut_frames(sampled, every, fps=30, video=out) == []


def test_cut_between_samples_is_placed_by_the_every_frame_branch(tmp_path):
    clip = colors(tmp_path / "c.mp4", [("red", 1.1), ("blue", 0.9)])
    cuts = cut_frames(*scene_changes(clip), fps=30, video=clip)
    assert len(cuts) == 1 and abs(cuts[0] - 33) <= 1


def test_cut_on_frame_not_divisible_by_three(tmp_path):
    clip = colors(tmp_path / "c.mp4", [("red", 61 / 30), ("blue", 1.0)])
    assert cut_frames(*scene_changes(clip), fps=30, video=clip) == [61]


def test_weak_candidate_in_the_last_quarter_second_does_not_crash(tmp_path):
    from clip2d.cuts import histogram_similarity

    clip = colors(tmp_path / "c.mp4", [("red", 1.0)])
    assert histogram_similarity(clip, 0.95) == 1.0
