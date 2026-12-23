"""Question 6: a private build that says what holds the loop between two frames. on | off. Never committed."""
import pathlib
import subprocess
import sys

WT = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-plate')
O, H, V = (WT / 'crates/strehl-ui/src' / n for n in ('app-offscreen.rs', 'hdr-display.rs', 'photo-viewport.rs'))


def sub(path, old, new):
    t = path.read_bytes().decode('utf-8').replace('\r\n', '\n')
    assert t.count(old) == 1, (path.name, old[:60], t.count(old))
    path.write_bytes(t.replace(old, new).encode('utf-8'))


if sys.argv[1] == 'off':
    subprocess.run(['git', '-C', str(WT), 'checkout', '--', *[str(p) for p in (O, H, V)]], check=True)
    for p in (O, H, V):
        p.touch()
else:
    NOW = 'crate::frame_trace::ms(Instant::now())'
    SNOW = 'crate::frame_trace::ms(std::time::Instant::now())'
    sub(O, "            render.device.poll(wgpu::PollType::Poll)?;\n            let pause = if traced {",
        "            let poll_from = %s;\n            render.device.poll(wgpu::PollType::Poll)?;\n            let poll_to = %s;\n"
        "            if poll_to - poll_from > 8.0 { eprintln!(\"LATE poll {poll_from:.1} to {poll_to:.1}\"); }\n            let pause = if traced {" % (NOW, NOW))
    sub(O, "            std::thread::sleep(pause.min(deadline.saturating_duration_since(Instant::now())));\n",
        "            let sleep_from = %s;\n            std::thread::sleep(pause.min(deadline.saturating_duration_since(Instant::now())));\n            let sleep_to = %s;\n"
        "            if sleep_to - sleep_from > pause.as_secs_f64() * 1000.0 + 8.0 { eprintln!(\"LATE sleep {sleep_from:.1} to {sleep_to:.1}, asked {:.1}\", pause.as_secs_f64() * 1000.0); }\n" % (NOW, NOW))
    sub(O, "            before_frame(&mut app, time);\n            eframe::App::raw_input_hook(&mut app, &ctx, &mut raw);\n            let output = ctx.run(raw, |ctx| {",
        "            let hook_from = %s;\n            before_frame(&mut app, time);\n            eframe::App::raw_input_hook(&mut app, &ctx, &mut raw);\n            let hook_to = %s;\n"
        "            if hook_to - hook_from > 8.0 { eprintln!(\"LATE hook {hook_from:.1} to {hook_to:.1}\"); }\n            let output = ctx.run(raw, |ctx| {" % (NOW, NOW))
    t = H.read_bytes().decode('utf-8').replace('\r\n', '\n')
    old = "        self.0.render.queue.write_texture(\n"
    assert t.count(old) == 2
    a, b, c = t.split(old)
    mark = "        let from = %s;\n" % SNOW
    end = "            texture.size(),\n        );\n"
    said = end + "        eprintln!(\"UPLOAD {width} x {height} {from:.1} to {:.1}\", " + SNOW + ");\n"
    assert b.count(end) == 1 and c.count(end) == 1
    H.write_bytes((a + mark + old + b.replace(end, said) + mark + old + c.replace(end, said)).encode('utf-8'))
    sub(V, "        let outcome = std::panic::catch_unwind(AssertUnwindSafe(|| {\n            prepare_covered(\n",
        "        eprintln!(\"TILE {} from {:.1}\", key.stride, %s);\n        let outcome = std::panic::catch_unwind(AssertUnwindSafe(|| {\n            prepare_covered(\n" % SNOW)
print('ok')
