"""Elimina los documentos ficticios de BITALL identificados en el manifiesto local."""

from seed_database import (MANIFEST, TIMEOUT, SeedError, cli, load_manifest, owned_documents,
                           read_documents, show_counts)


def clear(db, args):
    manifest, plan = load_manifest(db)
    if manifest is None:
        print(f"Sin manifiesto en {MANIFEST}. Documentos por eliminar: 0.")
        return
    paths = manifest["documents"]
    present = read_documents(db, paths)
    created_at = owned_documents(manifest, plan, present)
    show_counts(present, "Documentos por eliminar")
    print(f"Rutas del manifiesto ya ausentes: {len(paths) - len(present)}")
    if args.paths:
        for path in paths:
            print(f"  {'eliminar' if path in present else 'ausente'}  {path}")
    if args.dry_run:
        return
    if created_at is None:
        raise SeedError("El lote pendiente no se ha confirmado. Repite la generación para resolver su estado.")
    if present:
        batch = db.batch()
        for path, snapshot in present.items():
            # Una modificación o sustitución durante la limpieza hace fallar el lote completo.
            option = db.write_option(last_update_time=snapshot.update_time)
            batch.delete(db.document(path), option=option)
        batch.commit(timeout=TIMEOUT, retry=None)
    MANIFEST.unlink()
    print(f"Eliminados {len(present)} documentos. Manifiesto retirado.")


if __name__ == "__main__":
    cli(clear, __doc__)
