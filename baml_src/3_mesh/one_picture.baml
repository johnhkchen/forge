// One picture to TRELLIS.2 and nothing else: no brief, no run folder, no
// Blender. For experiments that ask "what does TRELLIS make of this picture?"
// (scripts/course/ sends concept art of a crazy-golf hole this way).
//
//   baml run mesh_one_picture -- --picture <png> --out <folder>
//
// Writes <folder>/mesh.glb and <folder>/mesh.json (the job, its timings, its
// settings). PAID: one job on the RunPod endpoint, a few cents and a cold start.

function mesh_one_picture(
    picture: string,
    out: string,
    seed: int = 42,
    pipeline_type: "512" | "1024" | "1024_cascade" | "1536_cascade" = "1024_cascade",
    decimation_target: int = 300000,
    texture_size: int = 2048,
) -> string {
    let settings = MeshSettings {
        seed: seed,
        pipeline_type: pipeline_type,
        decimation_target: decimation_target,
        texture_size: texture_size,
    };
    let started = baml.time.Instant.now();
    let trellis = Trellis.from_env();
    //# Queue the job on RunPod
    let job = trellis.submit(baml.fs.open(picture, "r").bytes(), settings);
    log.info(`mesh: queued job ${job} for ${picture}`);
    //# Stream the GLB back and check it
    let items = trellis.collect(job);
    let glb = assemble(items);
    baml.fs.mkdir(out, baml.fs.MkdirOptions { recursive: true });
    baml.fs.write_bytes(`${out}/mesh.glb`, glb);
    let done = items.find((i) -> {
        i.kind == "done"
    });
    let record = MeshRecord {
        job_id: job,
        gpu: items
            .find((i) -> {
                i.kind == "info"
            })
            ?.gpu,
        bytes: glb.length(),
        volume_path: done?.volume_path,
        seconds: done?.seconds,
        wall_seconds: started.elapsed().to_seconds(),
        settings: settings,
    };
    baml.fs.write(`${out}/mesh.json`, baml.json.stringify(record, indent = 2));
    `${out}/mesh.glb`
}
