package app.controller;

import app.service.AddressRegistry;
import io.javalin.http.Context;

public final class AddressController {
    private final AddressRegistry addresses;

    public AddressController(AddressRegistry addresses) {
        this.addresses = addresses;
    }

    public void search(Context ctx) {
        ctx.header("Cache-Control", "no-store");
        ctx.json(addresses.search(ctx.queryParam("q")));
    }
}
