--- compiler-rt/test/sanitizer_common/TestCases/FreeBSD/procctl.cpp.orig
+++ compiler-rt/test/sanitizer_common/TestCases/FreeBSD/procctl.cpp
@@ -14,6 +14,14 @@
     return 0;
   }

+  // A launcher such as timeout may be our reaper instead of init.
+  // Establish ownership before testing the owned/real-init status invariant.
+  bool acquired_reaper = status.rs_flags == 0;
+  if (acquired_reaper) {
+    assert(procctl(P_PID, getpid(), PROC_REAP_ACQUIRE, nullptr) == 0);
+    assert(procctl(P_PID, getpid(), PROC_REAP_STATUS, &status) == 0);
+  }
+
   assert(status.rs_flags >= REAPER_STATUS_OWNED);

   res = procctl(P_PID, getpid(), PROC_ASLR_STATUS, &aslr);
@@ -22,7 +30,12 @@
     return 0;
   }

-  assert(aslr >= PROC_ASLR_FORCE_ENABLE);
+  // PROC_ASLR_STATUS also reports the active-image flag.
+  aslr &= ~PROC_ASLR_ACTIVE;
+  assert(aslr == PROC_ASLR_FORCE_ENABLE || aslr == PROC_ASLR_FORCE_DISABLE ||
+         aslr == PROC_ASLR_NOFORCE);

+  if (acquired_reaper)
+    assert(procctl(P_PID, getpid(), PROC_REAP_RELEASE, nullptr) == 0);
   return 0;
 }
