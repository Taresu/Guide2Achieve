from guide2achieve.core.guides import guide_links


def test_guide_links_are_filtered_by_achievement_and_encoded():
    links = guide_links(1020470, "Evoland Legendary Edition", "Master Collector & Co")
    labels = [l.label for l in links]
    assert labels == ["Guias da Steam", "Vídeo no YouTube", "Buscar na web"]
    steam, yt, web = (l.url for l in links)
    assert steam == ("https://steamcommunity.com/app/1020470/guides/"
                     "?searchText=Master+Collector+%26+Co&browsefilter=trend")
    assert yt.startswith("https://www.youtube.com/results?search_query=")
    assert "Evoland+Legendary+Edition+Master+Collector+%26+Co+achievement" in yt
    assert web.startswith("https://duckduckgo.com/?q=") and "%22Master+Collector+%26+Co%22" in web
