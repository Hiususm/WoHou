import pandas as pd

import utils as ut
import params as prms

def read_and_parse(path, start, print_info=True, calendar = False):
    if not isinstance(calendar,bool):
        raise Exception(f"'calendar' needs to be bolean. It is {calendar}.")
    wh = ut.cntrimport(path)
    if print_info:
        print("",
              f"- Start of the contract: {start}",
              "",
              "- All averages are corrected for holidays.",
              f"- Average time worked per {'calendar ' if calendar else 'contract '}week in the running year is the ",
              f"  total worked. I.e., if > {prms.TOTALTIMEDICT['TT']}h there is nothing to do anymore",
              f"- Time worked per {'calendar ' if calendar else 'contract '}week on average shows the hours worked ",
              f"  in the current {'calendar ' if calendar else 'contract '}year. I.e., if all stays as is, at the end ",
              f"  of the {'calendar ' if calendar else 'contract '}year the average time worked for [category] will be equal to this.",
              sep="\n", end="\n\n")
    wh = ut.ppndwkhrssm(wh, start)
    if print_info:
        ut.prntvrg(wh, start, col="weeksum",
                calendar = calendar)
        for cat in prms.CATEGORIES:
            col = "weeksum" + cat
            ut.prntvrg(wh, start, col,
                    calendar = calendar)
        total_hours(wh, since=start, print_info=True)
    return (wh, calendar)

def total_hours(wh, since, until=None, print_info=True):
    """
    Total hours worked from 'since' on.

    wh:     output of read_and_parse (the tuple) or the DataFrame in it.
    since:  first day that counts (inclusive). A datetime, a date,
            or a string such as "2025-09-01".
    until:  last day that counts (inclusive). None means up to the last
            entry in the csv.
    Returns a pd.Series with hours (float, no holiday correction):
            "Total" (all categories except EXCLUDEDCATEGORIES)
            and one entry per category in CATEGORIES.
    """
    if isinstance(wh, tuple):
        wh = wh[0]
    since = pd.Timestamp(since).normalize()
    cond = wh["date"] >= since
    if until is not None:
        until = pd.Timestamp(until).normalize()
        if until < since:
            raise Exception(f"'until' ({until.date()}) is before 'since' ({since.date()}).")
        cond = cond & (wh["date"] <= until)
    w = wh.loc[cond, :]

    totals = {"Total": ut.smtm(w)}
    for cat in prms.CATEGORIES:
        totals[cat] = ut.smtm(w, cat)
    hours = pd.Series({k: v.total_seconds() / 3600 for k, v in totals.items()},
                      name="hours")

    if print_info:
        excl = ", ".join(prms.CATEGODICT[c] for c in prms.EXCLUDEDCATEGORIES)
        period = f"{since.date()} to {until.date()}" if until is not None else f"{since.date()} on"
        print(f"Total time worked from {period}"
              f"{f' (without {excl})' if excl else ''}: "
              f"{hours['Total']:.2f}h ({ut.frmthm(hours['Total'])})")
        for cat in prms.CATEGORIES:
            note = " (not in the total)" if cat in prms.EXCLUDEDCATEGORIES else ""
            print(f"  {prms.CATEGODICT[cat]}{note}: "
                  f"{hours[cat]:.2f}h ({ut.frmthm(hours[cat])})")
        print("")
    return hours

def export_stats(wh, path, which, month, start, exclude = False):
    w = ut.chckclndr(wh[1], wh[0], start)
    if which is not None and which not in prms.CATEGORIES:
        raise Exception(f"'which' needs to be one of: {prms.CATEGORIES} or 'None'.")
    if not (isinstance(month, int) or month == "ALL"):
        raise Exception("'month' needs to be either an int or 'ALL'."
                        f"\nIt is '{month}'")

    if exclude:
        w = w.loc[~w["category"].isin(prms.EXCLUDEDCATEGORIES), :]
    if isinstance(month, int):
        print(f"Export for month:{month}")
        w = w.loc[w["date"].dt.month == month, :]
    else:
        print("The total time is exported.")

    if which is not None:
        print(f"Export only for '{which}'")
        cols = ["date", "start", "end", "activity",
                "diff" + which, "weeksum" + which, "weeksum_total" + which]
        w = w.loc[w["category"] == which, cols]
        w = w.assign(start=w["start"].dt.time, end=w["end"].dt.time)
        if isinstance(month, int):
            w = w.assign(**{"monthly_sum_" + which: w["diff" + which].cumsum()})
    else:
        incl = ~w["category"].isin(prms.EXCLUDEDCATEGORIES)
        monthly = w["diff"].where(incl).cumsum()
        w = w[prms.ALLTIMECOLUMNS]
        w = w.assign(started = w["start"].dt.time)
        w = w.assign(ended = w["end"].dt.time)
        w = w[prms.INFOLIST]
        if isinstance(month, int):
            w = w.assign(monthly_sum = monthly)

    w.to_csv(path, index=False)
    return None
