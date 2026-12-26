G='crates/strehl-gpu/src/'
def sub(path, pairs):
    s=open(path,encoding='utf-8',newline='').read(); crlf='\r\n' in s; s=s.replace('\r\n','\n')
    for a,b in pairs:
        assert s.count(a)==1,(path,s.count(a),a[:80]); s=s.replace(a,b)
    open(path,'w',encoding='utf-8',newline='').write(s.replace('\n','\r\n') if crlf else s)
sub(G+'lost.rs',[('''/// One more such poll.
''','''/// PLANTED: is this the `name`-th mapping whose callback is to be thrown away?
pub(crate) fn planted(name: &str) -> bool {
    static SEEN: Mutex<Vec<(String, usize)>> = Mutex::new(Vec::new());
    let mut seen = SEEN.lock().unwrap();
    let at = match seen.iter().position(|s| s.0 == name) {
        Some(at) => at,
        None => {
            seen.push((name.to_owned(), 0));
            seen.len() - 1
        }
    };
    seen[at].1 += 1;
    let hit = std::env::var(name).is_ok_and(|n| n == seen[at].1.to_string());
    if hit {
        eprintln!("probe           : thrown away: callback {} of {name}", seen[at].1);
    }
    hit
}

/// One more such poll.
'''),('Err(panic) if panic.starts_with(QUEUE_EMPTIED) =>','Err(panic) if panic.starts_with(QUEUE_EMPTIED) && std::env::var_os("PROBE_NOMEND").is_none() =>')])
sub(G+'group-check.rs',[('            if crate::lost::emptied() == asked {\n','            if crate::lost::emptied() == asked || std::env::var_os("PROBE_BARE").is_some() {\n')])
sub(G+'lib.rs',[('''    up.asked = lost::emptied();
''','''    up.asked = lost::emptied();
    let thrown = lost::planted("PROBE_UPLOAD");
'''),('''        .map_async(wgpu::MapMode::Write, move |r| {
            // After''','''        .map_async(wgpu::MapMode::Write, move |r| {
            if thrown {
                return lost::note_emptied();
            }
            // After'''),('''            let asked = lost::emptied();
            buffer
''','''            let asked = lost::emptied();
            let thrown = lost::planted("PROBE_MAPS");
            buffer
'''),('''                .map_async(wgpu::MapMode::Read, move |result| {
''','''                .map_async(wgpu::MapMode::Read, move |result| {
                    if thrown {
                        return lost::note_emptied();
                    }
''')])
