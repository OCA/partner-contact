import {registry} from "@web/core/registry";

const toggle = (label) => ({
    trigger: `.o_group_by_menu .o_accordion_toggle:contains(${label})`,
    run: "click",
});
const checkMenu = [
    {trigger: ".o_searchview_dropdown_toggler", run: "click"},
    toggle("Company Properties"),
    {trigger: ".o_accordion_values .dropdown-item:only-child:contains(Segment)"},
    toggle("Individual Properties"),
    {trigger: ".o_accordion_values .dropdown-item:only-child:contains(Hobby)"},
];

registry.category("web_tour.tours").add("partner_property_group_by", {
    steps: () => [
        ...checkMenu,
        {trigger: ".o_searchview_dropdown_toggler", run: "click"},
        {trigger: "body:not(:has(.o_group_by_menu))"},
        ...checkMenu,
        {
            trigger: ".o_accordion_values .dropdown-item:contains(Segment)",
            run: "click",
        },
        {trigger: ".o_facet_value:contains(Segment)"},
    ],
});
