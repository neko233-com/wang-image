# wang-image 0.2.0

Additive release of the exact Wang 1.0.11 source checkpoint
14831b180b402fad9a7f428cc12e1044a72c16c8. Dependency lock and executable source
are unchanged by the release metadata commit. The historical v0.1.0 tag is
not moved.

Scoped actual official Apple ARM64 compiler verification: baseline JPEG
encoder fixtures matched VM/native and independent FFmpeg decode/structure;
literal-only lossless WebP 7×5 RGBA fixture matched VM/WBC/native and
independent FFmpeg decode including hidden RGB at alpha zero. Public Image
wrapper actual output matched the direct codec output. WebP exact proof
is documented in [WebpVerification.md](WebpVerification.md).

WebP is genuine VP8L, not raw bytes in RIFF. It deliberately uses no transforms,
color cache or backreferences; no production compression ratio or generic
WebP decoder is claimed. JPEG scope is baseline supported profile only.
No generalized hardware, full image-format or other-target qualification
is inferred.

The updated 0.2.0 package manifest and unchanged exact installed dependency
lock passed Wang 1.0.11 strict ownership checking (98 functions, zero
diagnostics; receipt SHA-256
7890bfeb50c53caf2734effb640d61f7bbdc8f9dd23d7771ab0af35cb409abb2).
