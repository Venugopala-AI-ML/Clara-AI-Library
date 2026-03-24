interface Props {
  dateString: string;
}

const DateFormatter = ({ dateString }: Props): JSX.Element => {
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);

    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    const year = String(date.getFullYear()).slice(-2);

    let hours = date.getHours();
    const minutes = String(date.getMinutes()).padStart(2, '0');
    const ampm = hours >= 12 ? 'PM' : 'AM';

    hours = hours % 12 || 12;

    return `${month}/${day}/${year}, ${hours}:${minutes} ${ampm}`;
  };

  return <span>{formatDate(dateString)}</span>;
};

export default DateFormatter;
