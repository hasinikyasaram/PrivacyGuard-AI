// Generated from isolated synthetic scenarios. No live operator data.
export const judgeData = {
  "scenarios": [
    {
      "id": "normal_shopper",
      "title": "Normal Shopper",
      "message": "Normal Shopper finished \u2014 6 allowed, 0 limited (HTTP 429).",
      "events": [
        {
          "step": 1,
          "label": "Browse /store/products",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 2,
          "label": "Browse /store/products/prod-101",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 3,
          "label": "Browse /store/products/prod-103",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 4,
          "label": "Browse /store/products",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 5,
          "label": "Browse /store/products/prod-105",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 6,
          "label": "Browse /store/products/prod-107",
          "status_code": 200,
          "retry_after": null
        }
      ],
      "metrics": {
        "total_sessions": 1,
        "suspicious_sessions": 0,
        "active_restrictions": 0,
        "authorized_integrations": 0,
        "recovered_sessions": 0,
        "total_requests": 6,
        "allowed_requests": 6,
        "limited_requests": 0
      },
      "detector_mode": "isolation_forest",
      "session": {
        "session_id": "pgs_c3533c098fef19eb",
        "request_count": 6,
        "allowed_count": 6,
        "limited_count": 0,
        "risk_level": "low",
        "current_action": "allow",
        "anomaly_score": 0.4651,
        "score_explanation": "Isolation Forest anomaly indicator 0.47 (threshold 0.63, monitor 0.49). Measures how unusual this session's behavioral vector is relative to legitimate training traffic \u2014 NOT a probability that the visitor is a bot.",
        "corroborating_signals": [],
        "verified_integration": false,
        "recovery_status": "normal",
        "post_expiry_ok_count": 0,
        "requests_per_window": 6.0,
        "mean_interval_s": 1.1932,
        "std_interval_s": 0.3005,
        "repeated_route_ratio": 0.8,
        "burst_count": 0,
        "error_rate": 0.0
      },
      "decisions": [
        {
          "stage": "observe",
          "event_type": "activity_observed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.4651,
          "reasons": [
            "Behavioral metrics remain consistent with legitimate browsing."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.5093,
          "reasons": [
            "Mild behavioral deviation observed without sufficient corroboration to restrict.",
            "Signals observed: elevated score."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.6347,
          "reasons": [
            "Elevated anomaly indicator (0.63) without corroborating signals.",
            "Policy forbids restricting on anomaly score alone; monitoring instead."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "observe",
          "event_type": "activity_observed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.0,
          "reasons": [
            "Behavioral metrics remain consistent with legitimate browsing."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        }
      ],
      "session_count": 1
    },
    {
      "id": "fast_shopper",
      "title": "Fast Shopper",
      "message": "Fast Shopper finished \u2014 9 allowed, 0 limited (HTTP 429).",
      "events": [
        {
          "step": 1,
          "label": "Quick view /store/products",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 2,
          "label": "Quick view /store/products/prod-101",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 3,
          "label": "Quick view /store/products",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 4,
          "label": "Quick view /store/products/prod-102",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 5,
          "label": "Quick view /store/products/prod-103",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 6,
          "label": "Quick view /store/products",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 7,
          "label": "Quick view /store/products/prod-104",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 8,
          "label": "Quick view /store/products/prod-105",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 9,
          "label": "Quick view /store/products",
          "status_code": 200,
          "retry_after": null
        }
      ],
      "metrics": {
        "total_sessions": 1,
        "suspicious_sessions": 1,
        "active_restrictions": 0,
        "authorized_integrations": 0,
        "recovered_sessions": 0,
        "total_requests": 9,
        "allowed_requests": 9,
        "limited_requests": 0
      },
      "detector_mode": "isolation_forest",
      "session": {
        "session_id": "pgs_12d0b1129da70700",
        "request_count": 9,
        "allowed_count": 9,
        "limited_count": 0,
        "risk_level": "medium",
        "current_action": "monitor",
        "anomaly_score": 0.3699,
        "score_explanation": "Isolation Forest anomaly indicator 0.37 (threshold 0.63, monitor 0.49). Measures how unusual this session's behavioral vector is relative to legitimate training traffic \u2014 NOT a probability that the visitor is a bot.",
        "corroborating_signals": [
          "high_route_repetition"
        ],
        "verified_integration": false,
        "recovery_status": "normal",
        "post_expiry_ok_count": 0,
        "requests_per_window": 9.0,
        "mean_interval_s": 0.7358,
        "std_interval_s": 0.1592,
        "repeated_route_ratio": 0.875,
        "burst_count": 0,
        "error_rate": 0.0
      },
      "decisions": [
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.5977,
          "reasons": [
            "Mild behavioral deviation observed without sufficient corroboration to restrict.",
            "Signals observed: elevated score."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.6855,
          "reasons": [
            "Elevated anomaly indicator (0.69) without corroborating signals.",
            "Policy forbids restricting on anomaly score alone; monitoring instead."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "observe",
          "event_type": "activity_observed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.0,
          "reasons": [
            "Behavioral metrics remain consistent with legitimate browsing."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        }
      ],
      "session_count": 1
    },
    {
      "id": "authorized_bot",
      "title": "Authorized Inventory Bot",
      "message": "Authorized Inventory Bot finished \u2014 7 allowed, 0 limited (HTTP 429).",
      "events": [
        {
          "step": 1,
          "label": "Verified inventory sync #1",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 2,
          "label": "Verified inventory sync #2",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 3,
          "label": "Verified inventory sync #3",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 4,
          "label": "Verified inventory sync #4",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 5,
          "label": "Verified inventory sync #5",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 6,
          "label": "Verified inventory sync #6",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 7,
          "label": "Verified inventory sync #7",
          "status_code": 200,
          "retry_after": null
        }
      ],
      "metrics": {
        "total_sessions": 1,
        "suspicious_sessions": 0,
        "active_restrictions": 0,
        "authorized_integrations": 1,
        "recovered_sessions": 0,
        "total_requests": 7,
        "allowed_requests": 7,
        "limited_requests": 0
      },
      "detector_mode": "isolation_forest",
      "session": {
        "session_id": "pgs_b9d521eb393f300e",
        "request_count": 7,
        "allowed_count": 7,
        "limited_count": 0,
        "risk_level": "low",
        "current_action": "allow",
        "anomaly_score": 0.523,
        "score_explanation": "Isolation Forest anomaly indicator 0.52 (threshold 0.63, monitor 0.49). Measures how unusual this session's behavioral vector is relative to legitimate training traffic \u2014 NOT a probability that the visitor is a bot.",
        "corroborating_signals": [
          "short_inter_request_interval",
          "high_route_repetition"
        ],
        "verified_integration": true,
        "recovery_status": "normal",
        "post_expiry_ok_count": 0,
        "requests_per_window": 7.0,
        "mean_interval_s": 0.4319,
        "std_interval_s": 0.0056,
        "repeated_route_ratio": 1.0,
        "burst_count": 0,
        "error_rate": 0.0
      },
      "decisions": [
        {
          "stage": "investigate",
          "event_type": "activity_observed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.6149,
          "reasons": [
            "Server-side integration credential verified.",
            "Within configured quota (20 req/60s)."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "investigate",
          "event_type": "activity_observed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.0,
          "reasons": [
            "Server-side integration credential verified.",
            "Within configured quota (20 req/60s)."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        }
      ],
      "session_count": 1
    },
    {
      "id": "suspicious_scraper",
      "title": "Suspicious Scraper",
      "message": "Suspicious Scraper finished \u2014 6 allowed, 20 limited (HTTP 429).",
      "events": [
        {
          "step": 1,
          "label": "Repetitive scrape #1",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 2,
          "label": "Repetitive scrape #2",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 3,
          "label": "Repetitive scrape #3",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 4,
          "label": "Repetitive scrape #4",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 5,
          "label": "Repetitive scrape #5",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 6,
          "label": "Repetitive scrape #6",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 7,
          "label": "Repetitive scrape #7",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 8,
          "label": "Repetitive scrape #8",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 9,
          "label": "Repetitive scrape #9",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 10,
          "label": "Repetitive scrape #10",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 11,
          "label": "Repetitive scrape #11",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 12,
          "label": "Repetitive scrape #12",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 13,
          "label": "Repetitive scrape #13",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 14,
          "label": "Repetitive scrape #14",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 15,
          "label": "Repetitive scrape #15",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 16,
          "label": "Repetitive scrape #16",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 17,
          "label": "Repetitive scrape #17",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 18,
          "label": "Repetitive scrape #18",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 19,
          "label": "Repetitive scrape #19",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 20,
          "label": "Repetitive scrape #20",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 21,
          "label": "Repetitive scrape #21",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 22,
          "label": "Repetitive scrape #22",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 23,
          "label": "Repetitive scrape #23",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 24,
          "label": "Repetitive scrape #24",
          "status_code": 429,
          "retry_after": 20
        },
        {
          "step": 25,
          "label": "Repetitive scrape #25",
          "status_code": 429,
          "retry_after": 19
        },
        {
          "step": 26,
          "label": "Repetitive scrape #26",
          "status_code": 429,
          "retry_after": 19
        }
      ],
      "metrics": {
        "total_sessions": 1,
        "suspicious_sessions": 1,
        "active_restrictions": 1,
        "authorized_integrations": 0,
        "recovered_sessions": 0,
        "total_requests": 26,
        "allowed_requests": 6,
        "limited_requests": 20
      },
      "detector_mode": "isolation_forest",
      "session": {
        "session_id": "pgs_d3ebb9132d675948",
        "request_count": 26,
        "allowed_count": 6,
        "limited_count": 20,
        "risk_level": "high",
        "current_action": "temp_rate_limit",
        "anomaly_score": 0.5632,
        "score_explanation": "Isolation Forest anomaly indicator 0.56 (threshold 0.63, monitor 0.49). Measures how unusual this session's behavioral vector is relative to legitimate training traffic \u2014 NOT a probability that the visitor is a bot.",
        "corroborating_signals": [
          "short_inter_request_interval",
          "rapid_burst_activity",
          "high_route_repetition"
        ],
        "verified_integration": false,
        "recovery_status": "restricted",
        "post_expiry_ok_count": 0,
        "requests_per_window": 6.0,
        "mean_interval_s": 0.0593,
        "std_interval_s": 0.0056,
        "repeated_route_ratio": 1.0,
        "burst_count": 5,
        "error_rate": 0.0
      },
      "decisions": [
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=19s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=20s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=20s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=20s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=20s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=20s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=20s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=20s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "act",
          "event_type": "rate_limit_applied",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Suspicious pattern detected (isolation_forest): anomaly indicator 0.56.",
            "Corroborating signals (3): short_inter_request_interval, rapid_burst_activity, high_route_repetition.",
            "Proportionate temporary rate limit selected (never permanent block)."
          ],
          "http_status": 200,
          "outcome": "temporary_limit_applied"
        },
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.6149,
          "reasons": [
            "Mild behavioral deviation observed without sufficient corroboration to restrict.",
            "Signals observed: short_inter_request_interval, rapid_burst_activity."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.6768,
          "reasons": [
            "Elevated anomaly indicator (0.68) without corroborating signals.",
            "Policy forbids restricting on anomaly score alone; monitoring instead."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "observe",
          "event_type": "activity_observed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.0,
          "reasons": [
            "Behavioral metrics remain consistent with legitimate browsing."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        }
      ],
      "session_count": 1
    },
    {
      "id": "recovery_test",
      "title": "Recovery Test",
      "message": "Recovery Test finished \u2014 9 allowed, 3 limited (HTTP 429).",
      "events": [
        {
          "step": 1,
          "label": "Burst #1",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 2,
          "label": "Burst #2",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 3,
          "label": "Burst #3",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 4,
          "label": "Burst #4",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 5,
          "label": "Burst #5",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 6,
          "label": "Burst #6",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 7,
          "label": "Burst #7",
          "status_code": 429,
          "retry_after": 4
        },
        {
          "step": 8,
          "label": "Verify 429 enforcement #1",
          "status_code": 429,
          "retry_after": 4
        },
        {
          "step": 9,
          "label": "Verify 429 enforcement #2",
          "status_code": 429,
          "retry_after": 4
        },
        {
          "step": 10,
          "label": "Reassess calm request #1",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 11,
          "label": "Reassess calm request #2",
          "status_code": 200,
          "retry_after": null
        },
        {
          "step": 12,
          "label": "Reassess calm request #3",
          "status_code": 200,
          "retry_after": null
        }
      ],
      "metrics": {
        "total_sessions": 1,
        "suspicious_sessions": 0,
        "active_restrictions": 0,
        "authorized_integrations": 0,
        "recovered_sessions": 1,
        "total_requests": 12,
        "allowed_requests": 9,
        "limited_requests": 3
      },
      "detector_mode": "isolation_forest",
      "session": {
        "session_id": "pgs_e9284c6af72a1e00",
        "request_count": 12,
        "allowed_count": 9,
        "limited_count": 3,
        "risk_level": "low",
        "current_action": "allow",
        "anomaly_score": 0.8104,
        "score_explanation": "Isolation Forest anomaly indicator 0.81 (threshold 0.63, monitor 0.49). Measures how unusual this session's behavioral vector is relative to legitimate training traffic \u2014 NOT a probability that the visitor is a bot.",
        "corroborating_signals": [
          "rapid_burst_activity",
          "high_route_repetition",
          "elevated_error_rate"
        ],
        "verified_integration": false,
        "recovery_status": "recovered",
        "post_expiry_ok_count": 3,
        "requests_per_window": 12.0,
        "mean_interval_s": 0.6464,
        "std_interval_s": 1.3152,
        "repeated_route_ratio": 0.9091,
        "burst_count": 8,
        "error_rate": 0.25
      },
      "decisions": [
        {
          "stage": "recover",
          "event_type": "recovery_confirmed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.8104,
          "reasons": [
            "Confirmed 3 subsequent acceptable requests after restriction expiry.",
            "Session reassessed and transitioned from restricted/expired to recovered."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "recover",
          "event_type": "activity_reassessed",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.8024,
          "reasons": [
            "Post-expiry reassessment in progress (2/3 acceptable requests observed).",
            "Session is not yet marked recovered until evidence threshold is met."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "recover",
          "event_type": "activity_reassessed",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.7954,
          "reasons": [
            "Post-expiry reassessment in progress (1/3 acceptable requests observed).",
            "Session is not yet marked recovered until evidence threshold is met."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "recover",
          "event_type": "restriction_expired",
          "risk_level": "high",
          "action": "monitor",
          "anomaly_score": 0.5632,
          "reasons": [
            "Temporary rate limit duration elapsed.",
            "Expiry alone does not confirm recovery; reassessing subsequent activity."
          ],
          "http_status": null,
          "outcome": "awaiting_reassessment"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=4s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=4s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "verify",
          "event_type": "excess_request_rejected",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Active temporary rate limit enforced in gateway.",
            "Returned HTTP 429 with Retry-After=4s."
          ],
          "http_status": 429,
          "outcome": "rejected_429"
        },
        {
          "stage": "act",
          "event_type": "rate_limit_applied",
          "risk_level": "high",
          "action": "temp_rate_limit",
          "anomaly_score": 0.5632,
          "reasons": [
            "Suspicious pattern detected (isolation_forest): anomaly indicator 0.56.",
            "Corroborating signals (3): short_inter_request_interval, rapid_burst_activity, high_route_repetition.",
            "Proportionate temporary rate limit selected (never permanent block)."
          ],
          "http_status": 200,
          "outcome": "temporary_limit_applied"
        },
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.6149,
          "reasons": [
            "Mild behavioral deviation observed without sufficient corroboration to restrict.",
            "Signals observed: short_inter_request_interval, rapid_burst_activity."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "investigate",
          "event_type": "anomaly_evaluated",
          "risk_level": "medium",
          "action": "monitor",
          "anomaly_score": 0.6768,
          "reasons": [
            "Elevated anomaly indicator (0.68) without corroborating signals.",
            "Policy forbids restricting on anomaly score alone; monitoring instead."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        },
        {
          "stage": "observe",
          "event_type": "activity_observed",
          "risk_level": "low",
          "action": "allow",
          "anomaly_score": 0.0,
          "reasons": [
            "Behavioral metrics remain consistent with legitimate browsing."
          ],
          "http_status": 200,
          "outcome": "allowed_2xx"
        }
      ],
      "session_count": 1
    }
  ],
  "privacy": {
    "allowed": [
      "auth_status",
      "route_category",
      "session_id",
      "status_category",
      "timestamp",
      "verified_integration"
    ],
    "excluded": [
      "ip_address",
      "x-forwarded-for",
      "x-real-ip",
      "name",
      "full_name",
      "email",
      "password",
      "passwd",
      "secret",
      "request_body",
      "body",
      "payload",
      "authorization",
      "auth_token",
      "token",
      "x-integration-key",
      "cookie",
      "set-cookie",
      "user-agent",
      "device_fingerprint",
      "fingerprint",
      "full_url",
      "url",
      "query_string",
      "query_params",
      "headers"
    ],
    "passed": true
  },
  "evaluation": {
    "test_sessions": 300,
    "approaches": [
      {
        "label": "Rate Threshold Baseline",
        "precision": 0.9211,
        "recall": 0.7,
        "false_positive_rate": 0.03,
        "f1": 0.7955
      },
      {
        "label": "Behavioral Rules",
        "precision": 0.8673,
        "recall": 0.98,
        "false_positive_rate": 0.075,
        "f1": 0.9202
      },
      {
        "label": "Isolation Forest + Policy",
        "precision": 0.8772,
        "recall": 1.0,
        "false_positive_rate": 0.07,
        "f1": 0.9346
      }
    ]
  }
} as const
