package org.triaevum.android;

/** Bounded diagnostics containing structural traces and native exception details. */
final class StartupReport {
    static String nativeException(String message) {
        if (message == null || message.isEmpty())
            return "Unclassified native exception; message omitted.";
        StringBuilder detail = new StringBuilder(Math.min(message.length(), 2048));
        for (int i = 0; i < message.length() && i < 2048; i++) {
            char character = message.charAt(i);
            detail.append(Character.isISOControl(character) ? ' ' : character);
        }
        String result = detail.toString().trim();
        return result.isEmpty() ? "Unclassified native exception; message omitted." : result;
    }

    private static String loaderFailure(String message) {
        if (message == null) return "";
        message = message.substring(0, Math.min(message.length(), 2048));
        java.util.regex.Matcher symbol = java.util.regex.Pattern.compile(
            "cannot locate symbol [\"']([A-Za-z_][A-Za-z0-9_]{0,127})[\"']").matcher(message);
        if (symbol.find()) return "Missing native symbol: " + symbol.group(1);
        for (String library : new String[]{"libTriAevum.so", "libSDL2.so", "libc++_shared.so",
                "libtriaevum_title_bootstrap.so", "libvulkan.so"})
            if (message.contains("library \"" + library + "\" not found"))
                return "Missing native library: " + library;
        if (message.contains("is not accessible for the namespace")) return "Native library blocked by Android linker namespace.";
        return "";
    }

    static String exception(Throwable error) {
        StringBuilder out = new StringBuilder();
        for (int causes = 0; error != null && causes < 4; causes++, error = error.getCause()) {
            out.append(error.getClass().getName()).append('\n');
            if (error instanceof UnsatisfiedLinkError) {
                String reason = loaderFailure(error.getMessage());
                if (!reason.isEmpty()) out.append(reason).append('\n');
            }
            StackTraceElement[] frames = error.getStackTrace();
            for (int i = 0; i < Math.min(frames.length, 12); i++)
                out.append("  ").append(frames[i].getClassName()).append('.').append(frames[i].getMethodName()).append(':').append(frames[i].getLineNumber()).append('\n');
        }
        return out.toString();
    }
}
