package app.config;

/** Starts the production database factory in a new JVM, including its initial system properties. */
public final class MigrationStartupProcess {
    private MigrationStartupProcess() {}

    public static void main(String[] args) {
        try (var factory = HibernateConfig.getEntityManagerFactory()) {
            if (!factory.isOpen()) throw new IllegalStateException("Database factory did not start");
        }
    }
}
