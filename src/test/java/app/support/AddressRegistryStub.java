package app.support;

import app.service.AddressRegistry;
import io.javalin.Javalin;
import io.javalin.http.Context;
import java.net.URI;
import java.time.Duration;
import java.util.Map;

/** Only the external registry is simulated; checkout uses the real HTTP and database paths. */
public final class AddressRegistryStub implements AutoCloseable {
    public static final String ID = "197b47fd-050a-40cb-85a9-11418e009374";
    public static final String LABEL = "Nr. Bjertvej 87A, Nr Bjert, 6000 Kolding";
    private final Javalin server;
    private record Response(int status, String body) {}
    private volatile Response override;

    public AddressRegistryStub() {
        server = Javalin.create(config -> config.showJavalinBanner = false);
        server.get("/adresser/soeg", ctx -> {
            if (replyOverride(ctx)) return;
            ctx.json(Map.of("status", "ok", "fund",
                "Sortemosevej".equals(ctx.queryParam("tekst"))
                        ? java.util.List.of(Map.of("id", "9d84dee8-c20f-438a-81df-f4c1df9ccbfe", "titel", "Sortemosevej 3450 Allerød", "type", "navngivenvejpostnummer"))
                        : java.util.List.of(Map.of("id", ID, "titel", LABEL, "type", "adresse"))));
        });
        server.get("/vask/", ctx -> {
            if (replyOverride(ctx)) return;
            ctx.json(Map.of(
                "vaskestatus", Map.of("kode", LABEL.equals(ctx.queryParam("adresse")) ? 1000 : -1000),
                "vaskeresultat", Map.of("adresse_id_lokalid", ID, "status", 3)));
        });
        server.get("/adresser/{id}", ctx -> {
            if (replyOverride(ctx)) return;
            if (!ID.equals(ctx.pathParam("id"))) { ctx.status(404); return; }
            ctx.contentType("application/json").result(addressJson());
        });
        server.start("127.0.0.1", 0);
    }

    public static String addressJson() {
        return """
                    {"status":"ok","adresse":{"id_lokalid":"%s","adressebetegnelse":"%s",
                    "status":"3","virkningtil":null,"registreringtil":null,
                    "husnummer":{"status":"3","virkningtil":null,"registreringtil":null,
                    "vejnavn":"Nr. Bjertvej","husnummertekst":"87A",
                    "postnummer":{"postnr":"6000","navn":"Kolding"}}}}
                    """.formatted(ID, LABEL);
    }

    public void respondWith(int status, String body) {
        override = new Response(status, body);
    }

    public void restore() {
        override = null;
    }

    private boolean replyOverride(Context ctx) {
        Response response = override;
        if (response == null) return false;
        ctx.status(response.status()).contentType("application/json").result(response.body());
        return true;
    }

    public AddressRegistry client() {
        return new AddressRegistry(URI.create("http://127.0.0.1:" + server.port() + "/"),
                "test-only-token", Duration.ofMillis(500));
    }

    @Override
    public void close() {
        server.stop();
    }
}
