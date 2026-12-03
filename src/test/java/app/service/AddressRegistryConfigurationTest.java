package app.service;

import java.net.URI;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class AddressRegistryConfigurationTest {
    @Test
    void retainsPublicDefaultAndResolvesFixturePaths() {
        assertEquals(URI.create("https://adressevaelger.dk/"), AddressRegistry.configuredBase(null));
        assertEquals(AddressRegistry.configuredBase(null), AddressRegistry.configuredBase("  "));
        assertEquals(URI.create("http://address:8080/adresser/soeg"),
                AddressRegistry.configuredBase(" http://address:8080 ").resolve("adresser/soeg"));
        assertEquals(URI.create("https://registry.example/prefix/adresser/soeg"),
                AddressRegistry.configuredBase("https://registry.example/prefix/").resolve("adresser/soeg"));
    }

    @Test
    void refusesInvalidBaseUrlsBeforeStartingRequests() {
        for (String value : new String[]{"/relative", "file:///tmp/fixture", "http://user:pass@address/",
                "http://address/?token=x", "http://address/#fragment"}) {
            assertThrows(IllegalArgumentException.class, () -> AddressRegistry.configuredBase(value));
        }
    }
}
