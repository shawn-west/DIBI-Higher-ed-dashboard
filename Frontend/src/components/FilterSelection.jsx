import { useState } from "react";
import "./FilterSelection.css";

function FilterSelection({
    label,
    column,
    options,
    isActive,
    onToggle,
    checkbox_items,
    setCheckbox
}) {
    const [search, setSearch] = useState("");

    return (
        <div>
            <button
                className="form-control combobox-toggle"
                type="button"
                onClick={onToggle}
            >
                <div className="combobox-value labelStyle">
                    {label}
                    <img
                        src="./images/DropdownArrow.png"
                        className="DropDownImage"
                        alt="dropdown image arrow"
                    />
                </div>
            </button>

            {isActive && (
                <div className="filterDropdown-menu">
                    <input
                        type="text"
                        className="form-control combobox-search-input"
                        placeholder="Search"
                        autoComplete="on"
                        value={search}
                        onChange={event => setSearch(event.target.value)}
                    />

                    {options.filter(option =>
                        option.toLowerCase().includes(search.toLowerCase())
                    ).map(selected_item => (
                        <label
                            key={selected_item}
                            className="CheckboxLabel dropdown-option"
                            
                        >
                            <input
                                type="checkbox"
                                checked={(checkbox_items[column] ?? []).includes(selected_item)}
                                onChange={() => setCheckbox(previousState => {
                                    const selected = previousState[column] ?? [];

                                    return {
                                        ...previousState,
                                        [column]: selected.includes(selected_item)
                                            ? selected.filter(item => item !== selected_item)
                                            : [...selected, selected_item]
                                    };
                                })}
                            />
                             <span
                                className="dropdown-option-text"
                                title={selected_item}
                            >
                                {selected_item}
                            </span>
                        </label>
                    ))}
                </div>
            )}
        </div>
    );
}

export default FilterSelection;