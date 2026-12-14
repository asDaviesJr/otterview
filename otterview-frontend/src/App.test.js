import { render, screen } from '@testing-library/react';
import App from './App';

// Changed in 2026: the original test was the Create React App placeholder
// ("learn react"), which this app never renders. These tests mock the API.
const items = [
  { id: 1, Comment: 'Congrats to the Chiefs', Date: '02/13/2023 03:26', PositiveSentiment: 0.581, NegativeSentiment: 0 },
  { id: 2, Comment: 'That call was terrible', Date: '02/13/2023 03:27', PositiveSentiment: 0, NegativeSentiment: 0.42 },
];

beforeEach(() => {
  global.fetch = jest.fn(() => Promise.resolve({ json: () => Promise.resolve(items) }));
});

afterEach(() => {
  delete global.fetch;
});

test('renders the heading', () => {
  render(<App />);
  expect(screen.getByText('An event sentiment analysis system.')).toBeInTheDocument();
});

test('renders one table row per item returned by the API', async () => {
  render(<App />);
  expect(await screen.findByText('Congrats to the Chiefs')).toBeInTheDocument();
  expect(screen.getByText('That call was terrible')).toBeInTheDocument();
  expect(screen.getByText('0.581')).toBeInTheDocument();
  expect(screen.getByText('Total Comments Gathered: 2')).toBeInTheDocument();
});
