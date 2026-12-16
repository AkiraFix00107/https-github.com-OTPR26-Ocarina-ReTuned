    @Override protected String[] getArguments() {
        try { PreparedGameStorage.migrateLegacy(this); }
        catch (java.io.IOException error) {
            throw new IllegalStateException("Prepared game storage migration failed.", error);
        }
        String[] randomized=RandomizerSession.arguments(this);
        if(randomized!=null) {
            try { return PreparedGameStorage.runtimeArguments(this, randomized); }
            catch (java.io.IOException error) {
                throw new IllegalStateException("Could not stage the prepared native game module.", error);
            }
        }
        File profile = new File(PreparedGameStorage.rootOrThrow(this), "native-launch.json");
        boolean hasTitlePlugin=false;
        try {
            org.json.JSONArray arguments = new JSONObject(new String(Files.readAllBytes(profile.toPath()), StandardCharsets.UTF_8)).getJSONArray("arguments");
            for (int index = 0; index + 1 < arguments.length(); ++index)
                if ("--title-plugin".equals(arguments.getString(index))) hasTitlePlugin=true;
        } catch (Exception error) { Log.w("ReTunedSetup", "Using legacy module location", error); }
        if(hasTitlePlugin) {
            try { return PreparedGameStorage.runtimeProfileArguments(this, profile); }
            catch (java.io.IOException error) {
                throw new IllegalStateException("Could not stage the prepared native game module.", error);
            }
        }
        return new String[] {
            "--launch-profile", profile.getAbsolutePath(),
            "--title-plugin", new File(getFilesDir(), "native/triaevum_title_aot.so").getAbsolutePath()
        };
    }
