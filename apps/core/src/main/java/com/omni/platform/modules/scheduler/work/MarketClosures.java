package com.omni.platform.modules.scheduler.work;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

import org.springframework.core.io.ClassPathResource;

/** Official whole-market weekday closures for the Vietnamese cash equity market. */
final class MarketClosures {
    private static final Set<LocalDate> DATES = loadDates();

    private MarketClosures() {}

    static boolean includes(LocalDate date) {
        return DATES.contains(date);
    }

    static List<LocalDate> inMonth(YearMonth month) {
        return DATES.stream().filter(date -> YearMonth.from(date).equals(month)).sorted().toList();
    }

    private static Set<LocalDate> loadDates() {
        try {
            return new ClassPathResource("calendar/vietnam-market-closures.txt")
                    .getContentAsString(StandardCharsets.UTF_8)
                    .lines()
                    .map(String::strip)
                    .filter(line -> !line.isEmpty() && !line.startsWith("#"))
                    .map(LocalDate::parse)
                    .collect(Collectors.toUnmodifiableSet());
        } catch (IOException failure) {
            throw new UncheckedIOException("Cannot load Vietnam market closures", failure);
        }
    }
}
