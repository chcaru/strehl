"""Round 4 (1): queued requests keep their dust dots across a restart, in a file of their own beside the
activity file, matched by queue id and a hash of the stored request (an older build can reuse ids)."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


patch('crates/strehl-ui/src/activity-queue.rs', [
('''/// The file's contents, or why they could not be read (then everything''',
'''/// Queued requests' dust dots, beside the activity file (whose strict format
/// an older build reads), each matched by queue id and the stored request.
#[derive(Serialize, Deserialize)]
struct QueuedDots {
    format: u32,
    items: Vec<(u64, String, Vec<strehl_edit::GroundSpot>)>,
}

fn request_hash(request: &FrozenRequest) -> String {
    use sha2::Digest as _;
    let bytes = serde_json::to_vec(request).unwrap_or_default();
    sha2::Sha256::digest(&bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

/// The file's contents, or why they could not be read (then everything'''),
('''        Ok(stored) => {
            let next_id = stored.queue.iter().map(|i| i.id).max().unwrap_or(0);''',
'''        Ok(mut stored) => {
            let dots = std::fs::read(strehl_edit::ground_spots_path(path))
                .ok()
                .and_then(|bytes| serde_json::from_slice::<QueuedDots>(&bytes).ok())
                .filter(|dots| dots.format == 1);
            for (id, hash, spots) in dots.map(|d| d.items).unwrap_or_default() {
                if let Some(item) = stored.queue.iter_mut().find(|i| i.id == id)
                    && request_hash(&item.request) == hash
                    && let Some(recipe) = item.request.recipe.as_mut()
                {
                    recipe.ground_spots = spots;
                }
            }
            let next_id = stored.queue.iter().map(|i| i.id).max().unwrap_or(0);'''),
('''    let parent = path.parent().context("The activity file has no folder")?;
    std::fs::create_dir_all(parent)?;''', '''    let parent = path.parent().context("The activity file has no folder")?;
    std::fs::create_dir_all(parent)?;
    let items: Vec<_> = queue
        .items
        .iter()
        .filter_map(|item| {
            let spots = &item.request.recipe.as_ref()?.ground_spots;
            (!spots.is_empty()).then(|| (item.id, request_hash(&item.request), spots.clone()))
        })
        .collect();
    let dots = strehl_edit::ground_spots_path(path);
    if items.is_empty() {
        let _ = std::fs::remove_file(&dots);
    } else {
        std::fs::write(&dots, serde_json::to_vec(&QueuedDots { format: 1, items })?)?;
    }'''),
])
print('ok')
