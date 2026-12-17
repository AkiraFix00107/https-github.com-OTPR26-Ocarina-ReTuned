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
        try { return PreparedGameStorage.runtimeProfileArguments(this, profile); }
        catch (java.io.IOException error) {
            throw new IllegalStateException("Could not stage the prepared native game module.", error);
        }
    }
