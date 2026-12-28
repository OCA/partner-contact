import {SearchModel} from "@web/search/search_model";
import {patch} from "@web/core/utils/patch";

patch(SearchModel.prototype, {
    /**
     * Core hides (and later duplicates) the group bys of a properties field when
     * another one has the same definition record, the company in our case.
     * To be removed when https://github.com/odoo/odoo/pull/313462 is merged.
     */
    async fillSearchViewItemsProperty() {
        const oldFields = {...this.searchViewFields};
        await super.fillSearchViewItemsProperty();
        const names = new Set();
        for (const item of Object.values(this.searchItems)) {
            const name = item.fieldName;
            // Core only sets again the fields of the properties that still exist
            if (!item.isProperty || this.searchViewFields[name] === oldFields[name]) {
                continue;
            }
            if (names.has(name)) {
                item.type = "group_by_property_deleted";
            } else {
                const isDate = ["date", "datetime"].includes(item.fieldType);
                item.type = isDate ? "dateGroupBy" : "groupBy";
            }
            names.add(name);
        }
    },
});
