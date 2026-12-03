package app.config;

import jakarta.persistence.EntityManagerFactory;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.HashSet;
import java.util.Properties;
import java.util.Set;
import org.flywaydb.core.Flyway;
import org.flywaydb.core.api.configuration.FluentConfiguration;
import org.flywaydb.core.api.output.MigrateResult;

/** Owns PostgreSQL migration execution and explicit enrollment of pre-Flyway installations. */
public final class DatabaseMigrations {
    private static final Set<String> EXISTING_TABLES = Set.of("complaints", "deliveries", "feedback", "menues",
            "orderline", "orders", "products", "restaurants", "users");

    private DatabaseMigrations() {}

    public static MigrateResult migrate(Properties database) {
        return configuration(database).load().migrate();
    }

    static FluentConfiguration configuration(Properties database) {
        String url = database.getProperty("hibernate.connection.url");
        if (url == null || !url.startsWith("jdbc:postgresql://")) {
            throw new IllegalArgumentException("MTOGO migrations require a PostgreSQL JDBC URL");
        }
        return Flyway.configure().dataSource(url, database.getProperty("hibernate.connection.username"),
                        database.getProperty("hibernate.connection.password"))
                .defaultSchema("public").schemas("public").locations("classpath:db/migration")
                .baselineOnMigrate(false).baselineVersion("1").baselineDescription("MTOGO existing schema")
                .cleanDisabled(true).validateOnMigrate(true).validateMigrationNaming(true).outOfOrder(false);
    }

    public static void baselineExisting(Properties database) {
        requireKnownExistingSchema(database);
        // Validate mappings without generating DDL before recording the operator's baseline.
        try (EntityManagerFactory validated = HibernateEmfBuilder.build(validationProperties(database), true)) {
            configuration(database).load().baseline();
        }
    }

    static Properties validationProperties(Properties database) {
        Properties properties = new Properties();
        properties.putAll(database);
        properties.setProperty("hibernate.hbm2ddl.auto", "validate");
        properties.setProperty("jakarta.persistence.schema-generation.database.action", "validate");
        return properties;
    }

    private static void requireKnownExistingSchema(Properties database) {
        Set<String> tables = new HashSet<>();
        try (Connection connection = DriverManager.getConnection(database.getProperty("hibernate.connection.url"),
                database.getProperty("hibernate.connection.username"), database.getProperty("hibernate.connection.password"))) {
            connection.setReadOnly(true);
            try (ResultSet rows = connection.getMetaData().getTables(null, "public", "%", new String[]{"TABLE"})) {
                while (rows.next()) tables.add(rows.getString("TABLE_NAME"));
            }
        } catch (SQLException e) {
            throw new IllegalStateException("Could not inspect the existing database before baseline", e);
        }
        if (!tables.equals(EXISTING_TABLES)) {
            throw new IllegalStateException("Baseline requires the nine existing MTOGO tables and no migration history; "
                    + "use migrate for an empty or already tracked database");
        }
    }

    public static void main(String[] args) {
        if (args.length != 1) throw new IllegalArgumentException("Use info, baseline-existing or migrate");
        Properties database = HibernateConfig.runtimeProperties();
        switch (args[0]) {
            case "baseline-existing" -> baselineExisting(database);
            case "migrate" -> {
                MigrateResult result = migrate(database);
                System.out.println("Applied database migrations: " + result.migrationsExecuted);
            }
            case "info" -> {
                for (var migration : configuration(database).load().info().all()) {
                    System.out.printf("version=%s state=%s description=%s%n", migration.getVersion(),
                            migration.getState(), migration.getDescription());
                }
            }
            default -> throw new IllegalArgumentException("Use info, baseline-existing or migrate");
        }
    }
}
