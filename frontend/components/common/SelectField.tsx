
interface SelectOption {
  label: string;
  value: string;
}

interface SelectFieldProps {
  label: string;
  value: string;
  options: SelectOption[];
  onChange: (value: string) => void;
  placeholder?: string;
  disabled?: boolean;
  required?: boolean;
  id?: string;
}

export default function SelectField({
  label,
  value,
  options,
  onChange,
  placeholder = "Select an option",
  disabled = false,
  required = false,
  id,
}: SelectFieldProps) {
  const selectId =
    id || `select-${label.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;

  return (
    <div className="common-select-field">
      <label htmlFor={selectId}>
        {label}
        {required && <span className="required-mark"> *</span>}
      </label>

      <select
        id={selectId}
        value={value}
        disabled={disabled}
        required={required}
        onChange={(event) => onChange(event.target.value)}
      >
        <option value="">{placeholder}</option>

        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}
