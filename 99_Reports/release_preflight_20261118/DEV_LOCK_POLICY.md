# ArcaneXus Release Development Lock Policy

Status: LOGICAL_LOCK_REQUIRED / NOT HARDWARE_WRITE_PROTECTED

1. Treat the extracted USB ArcaneXus tree as a release snapshot, not a working tree.
2. Do not edit files in place. Make changes in a separate development/staging copy.
3. Before any promotion, regenerate SHA-256 values and compare them against the release manifest.
4. A changed file invalidates the release snapshot until reviewed and re-manifested.
5. Keep the source and release copies distinct.
6. Do not enable runtime execution or authority merely because files are present on USB.
7. FAT32/exFAT and ordinary Android file managers do not guarantee Unix read-only permissions. The archive marks payload files read-only in ZIP metadata, but extraction tools may ignore those attributes. For enforceable write protection, use hardware write-protect media or a host operating system policy and verify it independently.

Release lock classification: policy-defined, integrity-verifiable, not physically immutable.
