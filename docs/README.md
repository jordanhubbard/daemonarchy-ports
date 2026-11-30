# Ports development documentation

The root `PROJECT.md` owns requirements and completeness. Original ports and
their native tests remain implementation authority.

- [Initial origin and shared framework](user/ports-units.md)
- [Authority and acceptance map](architecture/design-traceability.md)
- [Active native work](roadmap/active-work.md)
- [Retained native observation index](verification/README.md)
- [Ninja upstream test setup and native observations](verification/ninja-unit-tests-20261124.json)
- [Offline XML entity and catalog-upgrade observations](verification/xmlcharent-public-catalog-20261125.json)
- [Pathspec ancestor exclusion and native package checks](verification/pathspec-ancestor-exclusion-20261124.json)
- [Hatchling scoped ignore and source archive observations](verification/hatchling-scoped-ignore-20261124.json)

Use explicit `--repo jordanhubbard/daemonarchy-ports` for GitHub commands; the
fork's upstream repository must not receive downstream-only reviews. The owned
integration branch is `main`, matching the product's release checkout catalog
and HACKING.md. Track FreeBSD upstream `main` separately from the owned branch.
GitHub issues are disabled in this fork;
the product repository's DEV-001 and COMP-001 queues retain the parent work.

- [GDBM supplied-descriptor close-on-exec repair](verification/gdbm-cloexec-native-20261126.json)

- [PBR metadata compatibility observations](verification/pbr-importlib-metadata-native-20261126.json)

- [Linecache2 native consumer observations](verification/linecache2-native-consumers-20261126.json)

- [LZO2 original self-tests and pkg-config header failure](verification/lzo2-pkgconf-native-findings-20261126.json)

- [Pixman image-fill and loader-hook repair, native qualification](verification/pixman-fill-qualified-20261126.json)

- [VirtIO framebuffer object-extent controller regression](../verification/drm-virtio-framebuffer-bounds-development-20261130.json)

- [Current-kernel EFI/VirtIO display composition and pending acceptance](../verification/pi4-current-efi-display-composition-20261130.json)

- [Pi4 graphics software integration and retained acceptance boundaries](verification/pi4-software-integration-20261130.json)

- [Native XML catalog keyword expansion and private hook regression](verification/xmlcatalog-keyword-native-20261130.json)

- Fontconfig observations: [fresh default checks](verification/fontconfig-fresh-default-20261126.json), [JSON-C test prerequisites](verification/fontconfig-json-c-TEST-20261126.json), [JSON-C test coverage](verification/fontconfig-json-c-test-coverage-20261126.json), [nested cache trigger](verification/fontconfig-nested-trigger-repair-20261126.json), and [older cache baseline](verification/fontconfig-older-cache-baseline-20261126.json).

- [Hatchling complete original backend suite review and native boundaries](verification/hatchling-full-backend-review-20261130.json)
