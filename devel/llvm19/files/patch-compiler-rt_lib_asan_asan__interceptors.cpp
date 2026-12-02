Avoid re-entering strcpy for an empty strcat after validating both strings.
FreeBSD libc may implement strcat with strcpy; the empty append can then
produce a false strcpy-param-overlap report for the shared terminator.
The original StrArgsOverlapTest exercises this case without relaxing checks.

--- compiler-rt/lib/asan/asan_interceptors.cpp.orig
+++ compiler-rt/lib/asan/asan_interceptors.cpp
@@ -518,6 +518,11 @@
       uptr to_length = internal_strlen(to);
       ASAN_READ_STRING_OF_LEN(ctx, to, to_length, to_length);
       ASAN_WRITE_RANGE(ctx, to + to_length, from_length + 1);
+      // The checked empty append leaves the destination unchanged. Avoid
+      // libc forwarding it to an intercepted strcpy with identical pointers.
+      if (from_length == 0)
+        return to;
+
       // If the copying actually happens, the |from| string should not overlap
       // with the resulting string starting at |to|, which has a length of
       // to_length + from_length + 1.
