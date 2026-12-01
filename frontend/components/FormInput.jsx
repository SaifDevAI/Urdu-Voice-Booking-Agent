export default function FormInput({
  id,
  label,
  type = "text",
  value,
  onChange,
  placeholder = "",
  error = "",
  required = false,
}) {
  return (
    <div className="form-group">
      <label className="form-label" htmlFor={id}>
        {label} {required ? "*" : ""}
      </label>
      <input
        id={id}
        name={id}
        type={type}
        className="form-input"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        required={required}
      />
      {error && <span className="field-error">{error}</span>}
    </div>
  );
}
